"""
Módulo de recolección de datos financieros.

Este módulo se encarga de:
- Descargar datos históricos de precios usando yfinance
- Obtener métricas fundamentales de las empresas
- Guardar datos en base de datos SQLite
- Actualizar datos existentes
"""

import logging
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import time

import yfinance as yf
import pandas as pd
from tqdm import tqdm

from config import (
    DB_PATH,
    DB_SCHEMA,
    DB_INDICES,
    ALL_TICKERS,
    SP500_TICKERS,
    EUROPEAN_TICKERS,
    HISTORICAL_YEARS,
    DATA_INTERVAL,
)

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataCollector:
    """Clase para recolectar y almacenar datos financieros."""

    def __init__(self, db_path: str = str(DB_PATH)):
        """
        Inicializar el colector de datos.

        Args:
            db_path: Ruta a la base de datos SQLite
        """
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self._init_database()

    def _init_database(self) -> None:
        """Inicializar la base de datos con el schema necesario."""
        logger.info(f"Inicializando base de datos en {self.db_path}")

        with sqlite3.connect(self.db_path) as conn:
            # Crear tablas
            for table_name, schema in DB_SCHEMA.items():
                conn.execute(schema)
                logger.debug(f"Tabla '{table_name}' creada/verificada")

            # Crear índices
            for index_query in DB_INDICES:
                conn.execute(index_query)

            conn.commit()

        logger.info("Base de datos inicializada correctamente")

    def _get_connection(self) -> sqlite3.Connection:
        """Obtener conexión a la base de datos."""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
        return self.conn

    def download_historical_data(
        self,
        tickers: Optional[List[str]] = None,
        period_years: int = HISTORICAL_YEARS
    ) -> None:
        """
        Descargar datos históricos de precios para los tickers especificados.

        Args:
            tickers: Lista de tickers a descargar (default: ALL_TICKERS)
            period_years: Número de años de historia a descargar
        """
        if tickers is None:
            tickers = ALL_TICKERS

        logger.info(f"Descargando datos históricos para {len(tickers)} tickers")

        start_date = (datetime.now() - timedelta(days=period_years * 365)).strftime('%Y-%m-%d')
        end_date = datetime.now().strftime('%Y-%m-%d')

        successful = 0
        failed = 0

        for ticker in tqdm(tickers, desc="Descargando precios"):
            try:
                self._download_ticker_prices(ticker, start_date, end_date)
                successful += 1
                time.sleep(0.5)  # Evitar rate limiting
            except Exception as e:
                logger.error(f"Error descargando {ticker}: {str(e)}")
                failed += 1

        logger.info(f"Descarga completada: {successful} exitosos, {failed} fallidos")

    def _download_ticker_prices(
        self,
        ticker: str,
        start_date: str,
        end_date: str
    ) -> None:
        """
        Descargar datos de precios para un ticker específico.

        Args:
            ticker: Símbolo del ticker
            start_date: Fecha de inicio (YYYY-MM-DD)
            end_date: Fecha de fin (YYYY-MM-DD)
        """
        try:
            # Descargar datos
            stock = yf.Ticker(ticker)
            df = stock.history(start=start_date, end=end_date, interval=DATA_INTERVAL)

            if df.empty:
                logger.warning(f"No hay datos disponibles para {ticker}")
                return

            # Preparar datos para inserción
            df = df.reset_index()
            df['ticker'] = ticker
            df['date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')

            # Renombrar columnas
            df = df.rename(columns={
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })

            # Agregar adjusted close
            if 'Adj Close' in df.columns:
                df['adj_close'] = df['Adj Close']
            else:
                df['adj_close'] = df['close']

            # Seleccionar columnas relevantes
            df = df[['ticker', 'date', 'open', 'high', 'low', 'close', 'adj_close', 'volume']]

            # Guardar en base de datos
            with sqlite3.connect(self.db_path) as conn:
                # Eliminar datos existentes para este ticker
                conn.execute("DELETE FROM prices WHERE ticker = ?", (ticker,))

                # Insertar nuevos datos
                df.to_sql('prices', conn, if_exists='append', index=False)

            logger.debug(f"Datos de precios guardados para {ticker}: {len(df)} registros")

        except Exception as e:
            logger.error(f"Error en _download_ticker_prices para {ticker}: {str(e)}")
            raise

    def download_fundamentals(
        self,
        tickers: Optional[List[str]] = None
    ) -> None:
        """
        Descargar métricas fundamentales para los tickers especificados.

        Args:
            tickers: Lista de tickers a procesar (default: ALL_TICKERS)
        """
        if tickers is None:
            tickers = ALL_TICKERS

        logger.info(f"Descargando fundamentales para {len(tickers)} tickers")

        successful = 0
        failed = 0

        for ticker in tqdm(tickers, desc="Descargando fundamentales"):
            try:
                self._download_ticker_fundamentals(ticker)
                self._update_stock_info(ticker)
                successful += 1
                time.sleep(0.5)  # Evitar rate limiting
            except Exception as e:
                logger.error(f"Error descargando fundamentales de {ticker}: {str(e)}")
                failed += 1

        logger.info(f"Descarga de fundamentales completada: {successful} exitosos, {failed} fallidos")

    def _download_ticker_fundamentals(self, ticker: str) -> None:
        """
        Descargar métricas fundamentales para un ticker específico.

        Args:
            ticker: Símbolo del ticker
        """
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            # Extraer métricas fundamentales
            fundamentals = {
                'ticker': ticker,
                'date': datetime.now().strftime('%Y-%m-%d'),
                'pe_ratio': info.get('trailingPE', None),
                'pb_ratio': info.get('priceToBook', None),
                'roe': info.get('returnOnEquity', None),
                'roa': info.get('returnOnAssets', None),
                'debt_to_equity': info.get('debtToEquity', None),
                'current_ratio': info.get('currentRatio', None),
                'revenue_growth': info.get('revenueGrowth', None),
                'earnings_growth': info.get('earningsGrowth', None),
                'dividend_yield': info.get('dividendYield', None),
                'peg_ratio': info.get('pegRatio', None),
            }

            # Guardar en base de datos
            with sqlite3.connect(self.db_path) as conn:
                # Eliminar datos existentes para este ticker y fecha
                conn.execute(
                    "DELETE FROM fundamentals WHERE ticker = ? AND date = ?",
                    (ticker, fundamentals['date'])
                )

                # Insertar nuevos datos
                columns = ', '.join(fundamentals.keys())
                placeholders = ', '.join(['?' for _ in fundamentals])
                query = f"INSERT INTO fundamentals ({columns}) VALUES ({placeholders})"

                conn.execute(query, tuple(fundamentals.values()))
                conn.commit()

            logger.debug(f"Fundamentales guardados para {ticker}")

        except Exception as e:
            logger.error(f"Error en _download_ticker_fundamentals para {ticker}: {str(e)}")
            raise

    def _update_stock_info(self, ticker: str) -> None:
        """
        Actualizar información básica de la acción.

        Args:
            ticker: Símbolo del ticker
        """
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            # Determinar mercado
            market = "US" if ticker in SP500_TICKERS else "Europe"

            stock_info = {
                'ticker': ticker,
                'name': info.get('longName', ticker),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'market': market,
                'market_cap': info.get('marketCap', None),
            }

            # Guardar en base de datos
            with sqlite3.connect(self.db_path) as conn:
                # Usar INSERT OR REPLACE para actualizar
                query = """
                    INSERT OR REPLACE INTO stocks (ticker, name, sector, industry, market, market_cap)
                    VALUES (?, ?, ?, ?, ?, ?)
                """
                conn.execute(query, (
                    stock_info['ticker'],
                    stock_info['name'],
                    stock_info['sector'],
                    stock_info['industry'],
                    stock_info['market'],
                    stock_info['market_cap']
                ))
                conn.commit()

            logger.debug(f"Información actualizada para {ticker}")

        except Exception as e:
            logger.error(f"Error en _update_stock_info para {ticker}: {str(e)}")

    def update_data(
        self,
        tickers: Optional[List[str]] = None,
        update_prices: bool = True,
        update_fundamentals: bool = True
    ) -> None:
        """
        Actualizar datos existentes con información reciente.

        Args:
            tickers: Lista de tickers a actualizar (default: ALL_TICKERS)
            update_prices: Si actualizar precios
            update_fundamentals: Si actualizar fundamentales
        """
        if tickers is None:
            tickers = ALL_TICKERS

        logger.info(f"Actualizando datos para {len(tickers)} tickers")

        if update_prices:
            # Actualizar últimos 30 días de precios
            self.download_historical_data(tickers, period_years=30/365)

        if update_fundamentals:
            self.download_fundamentals(tickers)

        logger.info("Actualización de datos completada")

    def get_latest_prices(self, ticker: str, days: int = 252) -> pd.DataFrame:
        """
        Obtener precios recientes de un ticker.

        Args:
            ticker: Símbolo del ticker
            days: Número de días a recuperar

        Returns:
            DataFrame con precios
        """
        query = """
            SELECT date, open, high, low, close, adj_close, volume
            FROM prices
            WHERE ticker = ?
            ORDER BY date DESC
            LIMIT ?
        """

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=(ticker, days))
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')

        return df

    def get_fundamentals(self, ticker: str) -> Dict:
        """
        Obtener las métricas fundamentales más recientes de un ticker.

        Args:
            ticker: Símbolo del ticker

        Returns:
            Diccionario con métricas fundamentales
        """
        query = """
            SELECT *
            FROM fundamentals
            WHERE ticker = ?
            ORDER BY date DESC
            LIMIT 1
        """

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=(ticker,))

        if df.empty:
            return {}

        return df.iloc[0].to_dict()

    def get_all_tickers_with_data(self) -> List[str]:
        """
        Obtener lista de todos los tickers con datos en la base de datos.

        Returns:
            Lista de tickers
        """
        query = "SELECT DISTINCT ticker FROM stocks ORDER BY ticker"

        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn)

        return df['ticker'].tolist()

    def close(self) -> None:
        """Cerrar la conexión a la base de datos."""
        if self.conn:
            self.conn.close()
            self.conn = None


def main() -> None:
    """Función principal para ejecutar el colector de datos."""
    logger.info("Iniciando recolección de datos")

    collector = DataCollector()

    try:
        # Descargar datos históricos
        logger.info("Descargando datos históricos...")
        collector.download_historical_data()

        # Descargar fundamentales
        logger.info("Descargando métricas fundamentales...")
        collector.download_fundamentals()

        logger.info("Recolección de datos completada exitosamente")

    except Exception as e:
        logger.error(f"Error en recolección de datos: {str(e)}")
        raise
    finally:
        collector.close()


if __name__ == "__main__":
    main()
