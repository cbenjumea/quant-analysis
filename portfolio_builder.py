"""
Módulo de construcción y simulación de portfolios.

Este módulo se encarga de:
- Construir portfolios diversificados
- Calcular pesos óptimos (equal weight, market cap, etc.)
- Simular rendimiento con rebalanceo trimestral
- Análisis de riesgo y retorno
"""

import logging
import sqlite3
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta

import pandas as pd
import numpy as np
from dataclasses import dataclass

from config import (
    DB_PATH,
    WEIGHTING_STRATEGY,
    REBALANCE_FREQUENCY,
    INITIAL_CAPITAL,
    MAX_POSITION_SIZE,
    MIN_POSITION_SIZE,
    MAX_SECTOR_ALLOCATION,
)

logger = logging.getLogger(__name__)


@dataclass
class PortfolioMetrics:
    """Clase para almacenar métricas del portfolio."""
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    max_drawdown: float
    winning_days_pct: float
    final_value: float


class PortfolioBuilder:
    """Clase para construir y simular portfolios de inversión."""

    def __init__(self, db_path: str = str(DB_PATH)):
        """
        Inicializar el constructor de portfolios.

        Args:
            db_path: Ruta a la base de datos SQLite
        """
        self.db_path = db_path

    def _get_stock_info(self, tickers: List[str]) -> pd.DataFrame:
        """
        Obtener información de las acciones.

        Args:
            tickers: Lista de tickers

        Returns:
            DataFrame con información de stocks
        """
        placeholders = ','.join(['?' for _ in tickers])
        query = f"""
            SELECT ticker, name, sector, industry, market, market_cap
            FROM stocks
            WHERE ticker IN ({placeholders})
        """

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=tickers)

        return df

    def _get_price_data(
        self,
        tickers: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Obtener datos de precios para los tickers.

        Args:
            tickers: Lista de tickers
            start_date: Fecha de inicio (YYYY-MM-DD)
            end_date: Fecha de fin (YYYY-MM-DD)

        Returns:
            DataFrame con precios (formato wide: fecha x ticker)
        """
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')

        placeholders = ','.join(['?' for _ in tickers])
        query = f"""
            SELECT ticker, date, adj_close
            FROM prices
            WHERE ticker IN ({placeholders})
            AND date >= ?
            AND date <= ?
            ORDER BY date
        """

        params = tickers + [start_date, end_date]

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=params)

        # Pivotar a formato wide
        df_wide = df.pivot(index='date', columns='ticker', values='adj_close')
        df_wide.index = pd.to_datetime(df_wide.index)

        return df_wide

    def calculate_weights(
        self,
        tickers: List[str],
        strategy: str = WEIGHTING_STRATEGY
    ) -> Dict[str, float]:
        """
        Calcular pesos del portfolio según la estrategia.

        Args:
            tickers: Lista de tickers
            strategy: Estrategia de ponderación ('equal', 'market_cap', 'risk_parity')

        Returns:
            Diccionario con pesos por ticker
        """
        logger.info(f"Calculando pesos con estrategia: {strategy}")

        if strategy == "equal":
            return self._equal_weights(tickers)
        elif strategy == "market_cap":
            return self._market_cap_weights(tickers)
        elif strategy == "risk_parity":
            return self._risk_parity_weights(tickers)
        else:
            logger.warning(f"Estrategia {strategy} no reconocida, usando equal weight")
            return self._equal_weights(tickers)

    def _equal_weights(self, tickers: List[str]) -> Dict[str, float]:
        """
        Calcular pesos iguales para todos los tickers.

        Args:
            tickers: Lista de tickers

        Returns:
            Diccionario con pesos
        """
        weight = 1.0 / len(tickers)
        return {ticker: weight for ticker in tickers}

    def _market_cap_weights(self, tickers: List[str]) -> Dict[str, float]:
        """
        Calcular pesos basados en capitalización de mercado.

        Args:
            tickers: Lista de tickers

        Returns:
            Diccionario con pesos
        """
        stock_info = self._get_stock_info(tickers)

        # Filtrar tickers sin market cap
        stock_info = stock_info[stock_info['market_cap'].notna()].copy()

        if stock_info.empty:
            logger.warning("No hay datos de market cap, usando equal weight")
            return self._equal_weights(tickers)

        # Calcular pesos
        total_market_cap = stock_info['market_cap'].sum()
        weights = {}

        for _, row in stock_info.iterrows():
            weights[row['ticker']] = row['market_cap'] / total_market_cap

        # Para tickers sin market cap, asignar peso mínimo
        for ticker in tickers:
            if ticker not in weights:
                weights[ticker] = MIN_POSITION_SIZE

        # Normalizar
        total_weight = sum(weights.values())
        weights = {k: v / total_weight for k, v in weights.items()}

        return weights

    def _risk_parity_weights(self, tickers: List[str]) -> Dict[str, float]:
        """
        Calcular pesos usando risk parity (volatilidad inversa).

        Args:
            tickers: Lista de tickers

        Returns:
            Diccionario con pesos
        """
        # Obtener datos de precios del último año
        prices = self._get_price_data(tickers)

        # Calcular retornos diarios
        returns = prices.pct_change().dropna()

        # Calcular volatilidad
        volatilities = returns.std()

        # Pesos inversamente proporcionales a volatilidad
        inv_vol = 1 / volatilities
        weights = inv_vol / inv_vol.sum()

        return weights.to_dict()

    def check_diversification(
        self,
        tickers: List[str],
        weights: Dict[str, float]
    ) -> Tuple[bool, List[str]]:
        """
        Verificar que el portfolio cumple con reglas de diversificación.

        Args:
            tickers: Lista de tickers
            weights: Pesos del portfolio

        Returns:
            Tupla (es_válido, lista_de_violaciones)
        """
        violations = []
        stock_info = self._get_stock_info(tickers)

        # Verificar límites por posición
        for ticker, weight in weights.items():
            if weight > MAX_POSITION_SIZE:
                violations.append(
                    f"{ticker}: peso {weight:.2%} excede máximo {MAX_POSITION_SIZE:.2%}"
                )
            if weight < MIN_POSITION_SIZE:
                violations.append(
                    f"{ticker}: peso {weight:.2%} por debajo del mínimo {MIN_POSITION_SIZE:.2%}"
                )

        # Verificar límites por sector
        sector_weights = {}
        for ticker, weight in weights.items():
            sector_info = stock_info[stock_info['ticker'] == ticker]
            if not sector_info.empty:
                sector = sector_info.iloc[0]['sector']
                sector_weights[sector] = sector_weights.get(sector, 0) + weight

        for sector, weight in sector_weights.items():
            if weight > MAX_SECTOR_ALLOCATION:
                violations.append(
                    f"Sector {sector}: peso {weight:.2%} excede máximo {MAX_SECTOR_ALLOCATION:.2%}"
                )

        is_valid = len(violations) == 0

        if is_valid:
            logger.info("Portfolio pasa todas las verificaciones de diversificación")
        else:
            logger.warning(f"Portfolio tiene {len(violations)} violaciones de diversificación")

        return is_valid, violations

    def build_portfolio(
        self,
        tickers: List[str],
        weighting_strategy: str = WEIGHTING_STRATEGY,
        enforce_limits: bool = True
    ) -> Dict[str, float]:
        """
        Construir portfolio con los tickers especificados.

        Args:
            tickers: Lista de tickers
            weighting_strategy: Estrategia de ponderación
            enforce_limits: Si aplicar límites de diversificación

        Returns:
            Diccionario con pesos finales
        """
        logger.info(f"Construyendo portfolio con {len(tickers)} acciones")

        # Calcular pesos iniciales
        weights = self.calculate_weights(tickers, weighting_strategy)

        # Aplicar límites si se requiere
        if enforce_limits:
            weights = self._apply_position_limits(weights)
            weights = self._apply_sector_limits(tickers, weights)

        # Verificar diversificación
        is_valid, violations = self.check_diversification(tickers, weights)

        if not is_valid:
            logger.warning("Portfolio violations:")
            for violation in violations:
                logger.warning(f"  - {violation}")

        return weights

    def _apply_position_limits(self, weights: Dict[str, float]) -> Dict[str, float]:
        """
        Aplicar límites de posición individual.

        Args:
            weights: Pesos originales

        Returns:
            Pesos ajustados
        """
        adjusted_weights = weights.copy()

        # Limitar pesos máximos
        for ticker in adjusted_weights:
            if adjusted_weights[ticker] > MAX_POSITION_SIZE:
                adjusted_weights[ticker] = MAX_POSITION_SIZE

        # Normalizar
        total = sum(adjusted_weights.values())
        adjusted_weights = {k: v / total for k, v in adjusted_weights.items()}

        return adjusted_weights

    def _apply_sector_limits(
        self,
        tickers: List[str],
        weights: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Aplicar límites de sector.

        Args:
            tickers: Lista de tickers
            weights: Pesos originales

        Returns:
            Pesos ajustados
        """
        stock_info = self._get_stock_info(tickers)
        adjusted_weights = weights.copy()

        # Calcular pesos por sector
        while True:
            sector_weights = {}
            ticker_to_sector = {}

            for ticker in tickers:
                sector_info = stock_info[stock_info['ticker'] == ticker]
                if not sector_info.empty:
                    sector = sector_info.iloc[0]['sector']
                    ticker_to_sector[ticker] = sector
                    sector_weights[sector] = sector_weights.get(sector, 0) + adjusted_weights[ticker]

            # Verificar si algún sector excede el límite
            sectors_over_limit = {s: w for s, w in sector_weights.items() if w > MAX_SECTOR_ALLOCATION}

            if not sectors_over_limit:
                break

            # Reducir pesos de sectores que exceden el límite
            for sector, sector_weight in sectors_over_limit.items():
                scale_factor = MAX_SECTOR_ALLOCATION / sector_weight
                for ticker, ticker_sector in ticker_to_sector.items():
                    if ticker_sector == sector:
                        adjusted_weights[ticker] *= scale_factor

            # Normalizar
            total = sum(adjusted_weights.values())
            adjusted_weights = {k: v / total for k, v in adjusted_weights.items()}

        return adjusted_weights

    def simulate_portfolio(
        self,
        tickers: List[str],
        weights: Dict[str, float],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        initial_capital: float = INITIAL_CAPITAL,
        rebalance_freq: int = REBALANCE_FREQUENCY
    ) -> Tuple[pd.DataFrame, PortfolioMetrics]:
        """
        Simular rendimiento del portfolio con rebalanceo.

        Args:
            tickers: Lista de tickers
            weights: Pesos del portfolio
            start_date: Fecha de inicio
            end_date: Fecha de fin
            initial_capital: Capital inicial
            rebalance_freq: Frecuencia de rebalanceo en días

        Returns:
            Tupla (DataFrame con valores diarios, PortfolioMetrics)
        """
        logger.info("Simulando portfolio")

        # Obtener precios
        prices = self._get_price_data(tickers, start_date, end_date)

        # Asegurar que todos los tickers tengan datos
        available_tickers = [t for t in tickers if t in prices.columns]
        if len(available_tickers) < len(tickers):
            logger.warning(f"Solo {len(available_tickers)} de {len(tickers)} tickers tienen datos")

        prices = prices[available_tickers]

        # Forward fill para manejar días faltantes
        prices = prices.fillna(method='ffill')

        # Inicializar variables
        portfolio_values = []
        dates = prices.index.tolist()
        current_weights = weights.copy()
        last_rebalance = 0

        for i, date in enumerate(dates):
            # Rebalancear si es necesario
            if i == 0:
                # Primer día: invertir capital inicial
                shares = {}
                for ticker in available_tickers:
                    if ticker in current_weights and not pd.isna(prices.loc[date, ticker]):
                        allocated_capital = initial_capital * current_weights.get(ticker, 0)
                        shares[ticker] = allocated_capital / prices.loc[date, ticker]
                    else:
                        shares[ticker] = 0
            elif i - last_rebalance >= rebalance_freq:
                # Rebalancear
                portfolio_value = sum(
                    shares.get(ticker, 0) * prices.loc[date, ticker]
                    for ticker in available_tickers
                    if not pd.isna(prices.loc[date, ticker])
                )

                for ticker in available_tickers:
                    if ticker in current_weights and not pd.isna(prices.loc[date, ticker]):
                        allocated_capital = portfolio_value * current_weights.get(ticker, 0)
                        shares[ticker] = allocated_capital / prices.loc[date, ticker]

                last_rebalance = i

            # Calcular valor del portfolio
            portfolio_value = sum(
                shares.get(ticker, 0) * prices.loc[date, ticker]
                for ticker in available_tickers
                if not pd.isna(prices.loc[date, ticker])
            )

            portfolio_values.append({
                'date': date,
                'value': portfolio_value
            })

        # Crear DataFrame de resultados
        results = pd.DataFrame(portfolio_values)
        results.set_index('date', inplace=True)

        # Calcular métricas
        metrics = self._calculate_metrics(results, initial_capital)

        logger.info(f"Simulación completada: retorno total {metrics.total_return:.2%}")

        return results, metrics

    def _calculate_metrics(
        self,
        portfolio_values: pd.DataFrame,
        initial_capital: float
    ) -> PortfolioMetrics:
        """
        Calcular métricas de rendimiento del portfolio.

        Args:
            portfolio_values: DataFrame con valores del portfolio
            initial_capital: Capital inicial

        Returns:
            PortfolioMetrics con las métricas calculadas
        """
        values = portfolio_values['value'].values
        final_value = values[-1]
        total_return = (final_value - initial_capital) / initial_capital

        # Retorno anualizado
        days = len(values)
        years = days / 252  # Días de trading
        annualized_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0

        # Volatilidad
        returns = portfolio_values['value'].pct_change().dropna()
        volatility = returns.std() * np.sqrt(252)  # Anualizada

        # Sharpe ratio (asumiendo risk-free rate = 0)
        sharpe_ratio = annualized_return / volatility if volatility > 0 else 0

        # Maximum drawdown
        cummax = portfolio_values['value'].cummax()
        drawdown = (portfolio_values['value'] - cummax) / cummax
        max_drawdown = drawdown.min()

        # Winning days percentage
        winning_days = (returns > 0).sum()
        winning_days_pct = winning_days / len(returns) if len(returns) > 0 else 0

        return PortfolioMetrics(
            total_return=total_return,
            annualized_return=annualized_return,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            winning_days_pct=winning_days_pct,
            final_value=final_value
        )


def main() -> None:
    """Función principal para ejecutar el portfolio builder."""
    logging.basicConfig(level=logging.INFO)
    logger.info("Iniciando Portfolio Builder")

    # Ejemplo con algunos tickers
    example_tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA']

    builder = PortfolioBuilder()

    # Construir portfolio
    print("\n" + "=" * 80)
    print("CONSTRUYENDO PORTFOLIO")
    print("=" * 80)

    weights = builder.build_portfolio(example_tickers)

    print("\nPesos del portfolio:")
    for ticker, weight in sorted(weights.items(), key=lambda x: x[1], reverse=True):
        print(f"  {ticker}: {weight:.2%}")

    # Simular rendimiento
    print("\n" + "=" * 80)
    print("SIMULANDO RENDIMIENTO")
    print("=" * 80)

    results, metrics = builder.simulate_portfolio(example_tickers, weights)

    print(f"\nMétricas del Portfolio:")
    print(f"  Retorno Total: {metrics.total_return:.2%}")
    print(f"  Retorno Anualizado: {metrics.annualized_return:.2%}")
    print(f"  Volatilidad: {metrics.volatility:.2%}")
    print(f"  Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
    print(f"  Max Drawdown: {metrics.max_drawdown:.2%}")
    print(f"  Días Ganadores: {metrics.winning_days_pct:.2%}")
    print(f"  Valor Final: ${metrics.final_value:,.2f}")


if __name__ == "__main__":
    main()
