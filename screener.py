"""
Módulo de screening de acciones.

Este módulo implementa múltiples estrategias de screening:
- Value Screen: Búsqueda de acciones infravaloradas
- Momentum Screen: Acciones con fuerte tendencia alcista
- Quality Screen: Empresas de alta calidad financiera
- Combined Score: Ranking multi-factor
"""

import logging
import sqlite3
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import numpy as np

from config import (
    DB_PATH,
    VALUE_PARAMS,
    MOMENTUM_PARAMS,
    QUALITY_PARAMS,
    COMBINED_SCORE_WEIGHTS,
    TOP_N_STOCKS,
    DATA_DIR,
)

logger = logging.getLogger(__name__)


class StockScreener:
    """Clase para realizar screening de acciones con múltiples estrategias."""

    def __init__(self, db_path: str = str(DB_PATH)):
        """
        Inicializar el screener.

        Args:
            db_path: Ruta a la base de datos SQLite
        """
        self.db_path = db_path

    def _get_stock_data(self) -> pd.DataFrame:
        """
        Obtener datos consolidados de todas las acciones.

        Returns:
            DataFrame con información de stocks, precios y fundamentales
        """
        query = """
            SELECT
                s.ticker,
                s.name,
                s.sector,
                s.industry,
                s.market,
                s.market_cap,
                f.pe_ratio,
                f.pb_ratio,
                f.roe,
                f.roa,
                f.debt_to_equity,
                f.current_ratio,
                f.revenue_growth,
                f.earnings_growth,
                f.dividend_yield,
                f.peg_ratio,
                f.date as fundamental_date
            FROM stocks s
            LEFT JOIN (
                SELECT f1.*
                FROM fundamentals f1
                INNER JOIN (
                    SELECT ticker, MAX(date) as max_date
                    FROM fundamentals
                    GROUP BY ticker
                ) f2 ON f1.ticker = f2.ticker AND f1.date = f2.max_date
            ) f ON s.ticker = f.ticker
        """

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn)

        logger.info(f"Datos obtenidos para {len(df)} acciones")
        return df

    def _calculate_returns(self, ticker: str, periods: List[int]) -> Dict[str, float]:
        """
        Calcular retornos para diferentes periodos.

        Args:
            ticker: Símbolo del ticker
            periods: Lista de periodos en días de trading

        Returns:
            Diccionario con retornos por periodo
        """
        query = """
            SELECT date, adj_close
            FROM prices
            WHERE ticker = ?
            ORDER BY date DESC
            LIMIT ?
        """

        max_period = max(periods) + 10  # Buffer para días faltantes

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=(ticker, max_period))

        if df.empty or len(df) < max(periods):
            return {f"return_{p}d": np.nan for p in periods}

        df = df.sort_values('date')
        returns = {}

        for period in periods:
            if len(df) >= period + 1:
                start_price = df.iloc[-period - 1]['adj_close']
                end_price = df.iloc[-1]['adj_close']
                returns[f"return_{period}d"] = (end_price - start_price) / start_price
            else:
                returns[f"return_{period}d"] = np.nan

        return returns

    def _calculate_52w_high_distance(self, ticker: str) -> float:
        """
        Calcular distancia del precio actual al máximo de 52 semanas.

        Args:
            ticker: Símbolo del ticker

        Returns:
            Distancia porcentual (0.0 = en máximo, 1.0 = 100% por debajo)
        """
        query = """
            SELECT adj_close, high
            FROM prices
            WHERE ticker = ?
            ORDER BY date DESC
            LIMIT 252
        """

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=(ticker,))

        if df.empty:
            return np.nan

        current_price = df.iloc[0]['adj_close']
        high_52w = df['high'].max()

        if high_52w == 0:
            return np.nan

        distance = (high_52w - current_price) / high_52w
        return distance

    def value_screen(self, min_data_quality: float = 0.6) -> pd.DataFrame:
        """
        Screening de valor: Buscar acciones infravaloradas.

        Criterios:
        - P/E ratio < threshold
        - P/B ratio < threshold
        - ROE > threshold
        - Dividend yield > threshold

        Args:
            min_data_quality: Porcentaje mínimo de datos no nulos requeridos

        Returns:
            DataFrame con acciones que pasan el screening
        """
        logger.info("Ejecutando Value Screen")

        df = self._get_stock_data()

        # Filtrar datos con calidad suficiente
        required_cols = ['pe_ratio', 'pb_ratio', 'roe', 'dividend_yield']
        df['data_quality'] = df[required_cols].notna().sum(axis=1) / len(required_cols)
        df = df[df['data_quality'] >= min_data_quality].copy()

        # Aplicar filtros de valor
        mask = (
            (df['pe_ratio'] <= VALUE_PARAMS['max_pe_ratio']) &
            (df['pe_ratio'] > 0) &  # Evitar P/E negativos
            (df['pb_ratio'] <= VALUE_PARAMS['max_pb_ratio']) &
            (df['pb_ratio'] > 0) &
            (df['roe'] >= VALUE_PARAMS['min_roe']) &
            (df['dividend_yield'] >= VALUE_PARAMS['min_dividend_yield'])
        )

        result = df[mask].copy()

        # Calcular score de valor (menor es mejor para P/E y P/B, mayor para ROE y dividend)
        result['value_score'] = (
            (1 / result['pe_ratio']) * 0.25 +
            (1 / result['pb_ratio']) * 0.25 +
            result['roe'] * 0.25 +
            result['dividend_yield'] * 0.25
        )

        result = result.sort_values('value_score', ascending=False)

        logger.info(f"Value Screen: {len(result)} acciones encontradas")
        return result

    def momentum_screen(self, min_data_quality: float = 0.75) -> pd.DataFrame:
        """
        Screening de momentum: Buscar acciones con fuerte tendencia alcista.

        Criterios:
        - Retorno 6M > threshold
        - Retorno 3M > threshold
        - Retorno 1M > threshold
        - Cerca del máximo de 52 semanas

        Args:
            min_data_quality: Porcentaje mínimo de datos no nulos requeridos

        Returns:
            DataFrame con acciones que pasan el screening
        """
        logger.info("Ejecutando Momentum Screen")

        df = self._get_stock_data()

        # Calcular retornos para cada ticker
        returns_data = []

        for ticker in df['ticker'].unique():
            returns = self._calculate_returns(ticker, [21, 63, 126])  # 1M, 3M, 6M aprox
            distance_52w = self._calculate_52w_high_distance(ticker)

            returns_data.append({
                'ticker': ticker,
                'return_1m': returns.get('return_21d', np.nan),
                'return_3m': returns.get('return_63d', np.nan),
                'return_6m': returns.get('return_126d', np.nan),
                'distance_from_52w_high': distance_52w
            })

        returns_df = pd.DataFrame(returns_data)
        df = df.merge(returns_df, on='ticker')

        # Filtrar datos con calidad suficiente
        required_cols = ['return_1m', 'return_3m', 'return_6m', 'distance_from_52w_high']
        df['data_quality'] = df[required_cols].notna().sum(axis=1) / len(required_cols)
        df = df[df['data_quality'] >= min_data_quality].copy()

        # Aplicar filtros de momentum
        mask = (
            (df['return_6m'] >= MOMENTUM_PARAMS['min_return_6m']) &
            (df['return_3m'] >= MOMENTUM_PARAMS['min_return_3m']) &
            (df['return_1m'] >= MOMENTUM_PARAMS['min_return_1m']) &
            (df['distance_from_52w_high'] <= MOMENTUM_PARAMS['max_distance_from_52w_high'])
        )

        result = df[mask].copy()

        # Calcular score de momentum
        result['momentum_score'] = (
            result['return_6m'] * 0.30 +
            result['return_3m'] * 0.30 +
            result['return_1m'] * 0.20 +
            (1 - result['distance_from_52w_high']) * 0.20
        )

        result = result.sort_values('momentum_score', ascending=False)

        logger.info(f"Momentum Screen: {len(result)} acciones encontradas")
        return result

    def quality_screen(self, min_data_quality: float = 0.6) -> pd.DataFrame:
        """
        Screening de calidad: Buscar empresas de alta calidad financiera.

        Criterios:
        - ROE > threshold
        - Debt/Equity < threshold
        - Revenue growth > threshold
        - Current ratio > threshold

        Args:
            min_data_quality: Porcentaje mínimo de datos no nulos requeridos

        Returns:
            DataFrame con acciones que pasan el screening
        """
        logger.info("Ejecutando Quality Screen")

        df = self._get_stock_data()

        # Filtrar datos con calidad suficiente
        required_cols = ['roe', 'debt_to_equity', 'revenue_growth', 'current_ratio']
        df['data_quality'] = df[required_cols].notna().sum(axis=1) / len(required_cols)
        df = df[df['data_quality'] >= min_data_quality].copy()

        # Aplicar filtros de calidad
        mask = (
            (df['roe'] >= QUALITY_PARAMS['min_roe']) &
            (df['debt_to_equity'] <= QUALITY_PARAMS['max_debt_to_equity']) &
            (df['debt_to_equity'] >= 0) &
            (df['revenue_growth'] >= QUALITY_PARAMS['min_revenue_growth']) &
            (df['current_ratio'] >= QUALITY_PARAMS['min_current_ratio'])
        )

        result = df[mask].copy()

        # Calcular score de calidad
        result['quality_score'] = (
            result['roe'] * 0.35 +
            (1 / (result['debt_to_equity'] + 0.1)) * 0.25 +  # +0.1 para evitar div/0
            result['revenue_growth'] * 0.25 +
            (result['current_ratio'] / 10) * 0.15  # Normalizar
        )

        result = result.sort_values('quality_score', ascending=False)

        logger.info(f"Quality Screen: {len(result)} acciones encontradas")
        return result

    def combined_score(
        self,
        top_n: int = TOP_N_STOCKS,
        export_path: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Calcular score combinado de múltiples estrategias.

        Combina los scores de value, momentum y quality con pesos configurables
        para generar un ranking multi-factor.

        Args:
            top_n: Número de acciones top a retornar
            export_path: Ruta para exportar resultados a CSV

        Returns:
            DataFrame con ranking de acciones
        """
        logger.info("Calculando Combined Score")

        # Obtener todas las acciones
        df = self._get_stock_data()

        # Calcular scores individuales SIN filtrar
        # VALUE SCORE
        value_scores = []
        for idx, row in df.iterrows():
            if pd.notna(row['pe_ratio']) and pd.notna(row['pb_ratio']) and pd.notna(row['roe']) and pd.notna(row['dividend_yield']):
                if row['pe_ratio'] > 0 and row['pb_ratio'] > 0:
                    score = (
                        (1 / row['pe_ratio']) * 0.25 +
                        (1 / row['pb_ratio']) * 0.25 +
                        row['roe'] * 0.25 +
                        row['dividend_yield'] * 0.25
                    )
                    value_scores.append({'ticker': row['ticker'], 'value_score': score})

        value_df = pd.DataFrame(value_scores) if value_scores else pd.DataFrame(columns=['ticker', 'value_score'])

        # MOMENTUM SCORE
        momentum_scores = []
        for ticker in df['ticker'].unique():
            returns = self._calculate_returns(ticker, [21, 63, 126])
            distance_52w = self._calculate_52w_high_distance(ticker)

            if all(pd.notna(v) for v in [returns.get('return_21d'), returns.get('return_63d'), returns.get('return_126d'), distance_52w]):
                score = (
                    returns.get('return_6m', returns.get('return_126d', 0)) * 0.30 +
                    returns.get('return_3m', returns.get('return_63d', 0)) * 0.30 +
                    returns.get('return_1m', returns.get('return_21d', 0)) * 0.20 +
                    (1 - distance_52w) * 0.20
                )
                momentum_scores.append({'ticker': ticker, 'momentum_score': score})

        momentum_df = pd.DataFrame(momentum_scores) if momentum_scores else pd.DataFrame(columns=['ticker', 'momentum_score'])

        # QUALITY SCORE
        quality_scores = []
        for idx, row in df.iterrows():
            if all(pd.notna(row[col]) for col in ['roe', 'debt_to_equity', 'revenue_growth', 'current_ratio']):
                score = (
                    row['roe'] * 0.40 +
                    (1 / (row['debt_to_equity'] + 1)) * 0.30 +
                    row['revenue_growth'] * 0.20 +
                    (row['current_ratio'] / 3) * 0.10
                )
                quality_scores.append({'ticker': row['ticker'], 'quality_score': score})

        quality_df = pd.DataFrame(quality_scores) if quality_scores else pd.DataFrame(columns=['ticker', 'quality_score'])

        # Normalizar scores
        if not value_df.empty and len(value_df) > 1:
            value_df['value_score_norm'] = (
                (value_df['value_score'] - value_df['value_score'].min()) /
                (value_df['value_score'].max() - value_df['value_score'].min())
            )
        elif not value_df.empty:
            value_df['value_score_norm'] = 0.5

        if not momentum_df.empty and len(momentum_df) > 1:
            momentum_df['momentum_score_norm'] = (
                (momentum_df['momentum_score'] - momentum_df['momentum_score'].min()) /
                (momentum_df['momentum_score'].max() - momentum_df['momentum_score'].min())
            )
        elif not momentum_df.empty:
            momentum_df['momentum_score_norm'] = 0.5

        if not quality_df.empty and len(quality_df) > 1:
            quality_df['quality_score_norm'] = (
                (quality_df['quality_score'] - quality_df['quality_score'].min()) /
                (quality_df['quality_score'].max() - quality_df['quality_score'].min())
            )
        elif not quality_df.empty:
            quality_df['quality_score_norm'] = 0.5

        # Combinar todos los tickers
        all_tickers = set(df['ticker'].tolist())

        # Crear DataFrame combinado
        combined_data = []
        for ticker in all_tickers:
            value_score = value_df[value_df['ticker'] == ticker]['value_score_norm'].values
            value_score = value_score[0] if len(value_score) > 0 else 0

            momentum_score = momentum_df[momentum_df['ticker'] == ticker]['momentum_score_norm'].values
            momentum_score = momentum_score[0] if len(momentum_score) > 0 else 0

            quality_score = quality_df[quality_df['ticker'] == ticker]['quality_score_norm'].values
            quality_score = quality_score[0] if len(quality_score) > 0 else 0

            # Calcular score combinado
            combined = (
                value_score * COMBINED_SCORE_WEIGHTS['value'] +
                momentum_score * COMBINED_SCORE_WEIGHTS['momentum'] +
                quality_score * COMBINED_SCORE_WEIGHTS['quality']
            )

            # Obtener información adicional
            stock_info = df[df['ticker'] == ticker].iloc[0] if len(df[df['ticker'] == ticker]) > 0 else None

            if stock_info is not None:
                combined_data.append({
                    'ticker': ticker,
                    'name': stock_info['name'],
                    'sector': stock_info['sector'],
                    'market': stock_info['market'],
                    'market_cap': stock_info['market_cap'],
                    'value_score': value_score,
                    'momentum_score': momentum_score,
                    'quality_score': quality_score,
                    'combined_score': combined,
                })

        result = pd.DataFrame(combined_data)

        if not result.empty:
            result = result.sort_values('combined_score', ascending=False).head(top_n)
        else:
            logger.warning("No se pudieron calcular scores para ninguna acción")
            return pd.DataFrame(columns=['ticker', 'name', 'sector', 'market', 'market_cap', 'value_score', 'momentum_score', 'quality_score', 'combined_score'])

        # Exportar si se especifica ruta
        if export_path:
            export_file = Path(export_path)
            result.to_csv(export_file, index=False)
            logger.info(f"Resultados exportados a {export_file}")
        else:
            # Exportar por defecto
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            default_path = DATA_DIR / f"top_stocks_{timestamp}.csv"
            result.to_csv(default_path, index=False)
            logger.info(f"Resultados exportados a {default_path}")

        logger.info(f"Combined Score: Top {len(result)} acciones identificadas")
        return result

    def get_screen_summary(self) -> Dict[str, pd.DataFrame]:
        """
        Obtener resumen de todas las estrategias de screening.

        Returns:
            Diccionario con DataFrames de cada estrategia
        """
        return {
            'value': self.value_screen(),
            'momentum': self.momentum_screen(),
            'quality': self.quality_screen(),
            'combined': self.combined_score()
        }


def main() -> None:
    """Función principal para ejecutar el screener."""
    logging.basicConfig(level=logging.INFO)
    logger.info("Iniciando Stock Screener")

    screener = StockScreener()

    # Ejecutar cada estrategia
    print("\n" + "=" * 80)
    print("VALUE SCREEN")
    print("=" * 80)
    value_stocks = screener.value_screen()
    print(value_stocks[['ticker', 'name', 'sector', 'pe_ratio', 'pb_ratio', 'roe', 'dividend_yield', 'value_score']].head(10))

    print("\n" + "=" * 80)
    print("MOMENTUM SCREEN")
    print("=" * 80)
    momentum_stocks = screener.momentum_screen()
    print(momentum_stocks[['ticker', 'name', 'sector', 'return_6m', 'return_3m', 'return_1m', 'momentum_score']].head(10))

    print("\n" + "=" * 80)
    print("QUALITY SCREEN")
    print("=" * 80)
    quality_stocks = screener.quality_screen()
    print(quality_stocks[['ticker', 'name', 'sector', 'roe', 'debt_to_equity', 'revenue_growth', 'quality_score']].head(10))

    print("\n" + "=" * 80)
    print("COMBINED SCORE - TOP 20")
    print("=" * 80)
    top_stocks = screener.combined_score(top_n=20)
    print(top_stocks[['ticker', 'name', 'sector', 'market', 'combined_score']].head(20))


if __name__ == "__main__":
    main()
