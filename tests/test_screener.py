"""
Tests para el módulo de screening.
"""

import pytest
import pandas as pd
import sqlite3
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).parent.parent))

from screener import StockScreener
from config import DB_SCHEMA


@pytest.fixture
def temp_db():
    """Crear una base de datos temporal para tests."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name

    # Crear schema
    with sqlite3.connect(db_path) as conn:
        for table_name, schema in DB_SCHEMA.items():
            conn.execute(schema)
        conn.commit()

        # Insertar datos de prueba
        # Stocks
        conn.execute("""
            INSERT INTO stocks (ticker, name, sector, industry, market, market_cap)
            VALUES
                ('TEST1', 'Test Company 1', 'Technology', 'Software', 'US', 1000000000),
                ('TEST2', 'Test Company 2', 'Finance', 'Banking', 'US', 500000000),
                ('TEST3', 'Test Company 3', 'Healthcare', 'Pharma', 'Europe', 2000000000)
        """)

        # Fundamentals
        conn.execute("""
            INSERT INTO fundamentals
            (ticker, date, pe_ratio, pb_ratio, roe, debt_to_equity, revenue_growth, dividend_yield, current_ratio)
            VALUES
                ('TEST1', '2024-01-01', 12.0, 1.5, 0.20, 0.3, 0.15, 0.025, 2.0),
                ('TEST2', '2024-01-01', 18.0, 2.5, 0.10, 0.8, 0.05, 0.015, 1.2),
                ('TEST3', '2024-01-01', 10.0, 1.2, 0.25, 0.2, 0.20, 0.030, 2.5)
        """)

        conn.commit()

    yield db_path

    # Cleanup
    Path(db_path).unlink(missing_ok=True)


class TestStockScreener:
    """Tests para la clase StockScreener."""

    def test_init(self, temp_db):
        """Test de inicialización del screener."""
        screener = StockScreener(db_path=temp_db)
        assert screener.db_path == temp_db

    def test_get_stock_data(self, temp_db):
        """Test de obtención de datos de stocks."""
        screener = StockScreener(db_path=temp_db)
        df = screener._get_stock_data()

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3  # 3 stocks de prueba
        assert 'ticker' in df.columns
        assert 'pe_ratio' in df.columns

    def test_value_screen_returns_dataframe(self, temp_db):
        """Test que value_screen retorna un DataFrame."""
        screener = StockScreener(db_path=temp_db)
        result = screener.value_screen()

        assert isinstance(result, pd.DataFrame)

    def test_value_screen_has_score(self, temp_db):
        """Test que value_screen calcula value_score."""
        screener = StockScreener(db_path=temp_db)
        result = screener.value_screen()

        if not result.empty:
            assert 'value_score' in result.columns

    def test_momentum_screen_returns_dataframe(self, temp_db):
        """Test que momentum_screen retorna un DataFrame."""
        screener = StockScreener(db_path=temp_db)
        result = screener.momentum_screen()

        assert isinstance(result, pd.DataFrame)

    def test_quality_screen_returns_dataframe(self, temp_db):
        """Test que quality_screen retorna un DataFrame."""
        screener = StockScreener(db_path=temp_db)
        result = screener.quality_screen()

        assert isinstance(result, pd.DataFrame)

    def test_quality_screen_has_score(self, temp_db):
        """Test que quality_screen calcula quality_score."""
        screener = StockScreener(db_path=temp_db)
        result = screener.quality_screen()

        if not result.empty:
            assert 'quality_score' in result.columns

    def test_combined_score_returns_dataframe(self, temp_db):
        """Test que combined_score retorna un DataFrame."""
        screener = StockScreener(db_path=temp_db)
        result = screener.combined_score(top_n=5)

        assert isinstance(result, pd.DataFrame)

    def test_combined_score_respects_top_n(self, temp_db):
        """Test que combined_score respeta el parámetro top_n."""
        screener = StockScreener(db_path=temp_db)
        result = screener.combined_score(top_n=2)

        # Puede haber menos de top_n si no hay suficientes datos
        assert len(result) <= 2

    def test_combined_score_has_all_scores(self, temp_db):
        """Test que combined_score incluye todos los scores."""
        screener = StockScreener(db_path=temp_db)
        result = screener.combined_score(top_n=5)

        if not result.empty:
            expected_cols = ['value_score', 'momentum_score', 'quality_score', 'combined_score']
            for col in expected_cols:
                assert col in result.columns

    def test_get_screen_summary(self, temp_db):
        """Test que get_screen_summary retorna un diccionario."""
        screener = StockScreener(db_path=temp_db)
        result = screener.get_screen_summary()

        assert isinstance(result, dict)
        expected_keys = {'value', 'momentum', 'quality', 'combined'}
        assert set(result.keys()) == expected_keys

        for key, df in result.items():
            assert isinstance(df, pd.DataFrame)
