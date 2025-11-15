"""
Tests para el módulo de construcción de portfolios.
"""

import pytest
import pandas as pd
import sqlite3
from pathlib import Path
import sys
import tempfile
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from portfolio_builder import PortfolioBuilder, PortfolioMetrics
from config import DB_SCHEMA


@pytest.fixture
def temp_db_with_prices():
    """Crear una base de datos temporal con datos de precios."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name

    # Crear schema
    with sqlite3.connect(db_path) as conn:
        for table_name, schema in DB_SCHEMA.items():
            conn.execute(schema)
        conn.commit()

        # Insertar stocks
        conn.execute("""
            INSERT INTO stocks (ticker, name, sector, industry, market, market_cap)
            VALUES
                ('TEST1', 'Test Company 1', 'Technology', 'Software', 'US', 1000000000),
                ('TEST2', 'Test Company 2', 'Finance', 'Banking', 'US', 500000000),
                ('TEST3', 'Test Company 3', 'Healthcare', 'Pharma', 'Europe', 2000000000)
        """)

        # Insertar precios simulados (30 días)
        base_date = datetime.now() - timedelta(days=30)
        for i in range(30):
            date = (base_date + timedelta(days=i)).strftime('%Y-%m-%d')
            # Precios que varían ligeramente
            conn.execute("""
                INSERT INTO prices (ticker, date, open, high, low, close, adj_close, volume)
                VALUES
                    ('TEST1', ?, 100, 105, 95, ?, ?, 1000000),
                    ('TEST2', ?, 50, 52, 48, ?, ?, 500000),
                    ('TEST3', ?, 200, 210, 190, ?, ?, 2000000)
            """, (date, 100 + i * 0.5, 100 + i * 0.5, date, 50 + i * 0.3, 50 + i * 0.3, date, 200 + i * 0.7, 200 + i * 0.7))

        conn.commit()

    yield db_path

    # Cleanup
    Path(db_path).unlink(missing_ok=True)


class TestPortfolioBuilder:
    """Tests para la clase PortfolioBuilder."""

    def test_init(self, temp_db_with_prices):
        """Test de inicialización del portfolio builder."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        assert builder.db_path == temp_db_with_prices

    def test_get_stock_info(self, temp_db_with_prices):
        """Test de obtención de información de stocks."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2']
        df = builder._get_stock_info(tickers)

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert 'ticker' in df.columns
        assert 'sector' in df.columns

    def test_get_price_data(self, temp_db_with_prices):
        """Test de obtención de datos de precios."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2']
        df = builder._get_price_data(tickers)

        assert isinstance(df, pd.DataFrame)
        assert 'TEST1' in df.columns
        assert 'TEST2' in df.columns
        assert len(df) > 0

    def test_equal_weights(self, temp_db_with_prices):
        """Test de cálculo de pesos iguales."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2', 'TEST3']
        weights = builder._equal_weights(tickers)

        assert isinstance(weights, dict)
        assert len(weights) == 3
        assert all(abs(w - 1/3) < 0.001 for w in weights.values())
        assert abs(sum(weights.values()) - 1.0) < 0.001

    def test_market_cap_weights(self, temp_db_with_prices):
        """Test de cálculo de pesos por capitalización."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2', 'TEST3']
        weights = builder._market_cap_weights(tickers)

        assert isinstance(weights, dict)
        assert len(weights) == 3
        # La suma debe ser 1
        assert abs(sum(weights.values()) - 1.0) < 0.001
        # TEST3 debe tener más peso (mayor market cap)
        assert weights['TEST3'] > weights['TEST2']

    def test_calculate_weights_equal(self, temp_db_with_prices):
        """Test de calculate_weights con estrategia equal."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2']
        weights = builder.calculate_weights(tickers, strategy='equal')

        assert isinstance(weights, dict)
        assert len(weights) == 2
        assert abs(sum(weights.values()) - 1.0) < 0.001

    def test_calculate_weights_market_cap(self, temp_db_with_prices):
        """Test de calculate_weights con estrategia market_cap."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2']
        weights = builder.calculate_weights(tickers, strategy='market_cap')

        assert isinstance(weights, dict)
        assert len(weights) == 2
        assert abs(sum(weights.values()) - 1.0) < 0.001

    def test_check_diversification(self, temp_db_with_prices):
        """Test de verificación de diversificación."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2', 'TEST3']
        weights = {'TEST1': 0.33, 'TEST2': 0.33, 'TEST3': 0.34}

        is_valid, violations = builder.check_diversification(tickers, weights)

        assert isinstance(is_valid, bool)
        assert isinstance(violations, list)

    def test_check_diversification_violates_max_position(self, temp_db_with_prices):
        """Test que detecta violación de posición máxima."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2']
        # Peso que excede MAX_POSITION_SIZE (0.10)
        weights = {'TEST1': 0.90, 'TEST2': 0.10}

        is_valid, violations = builder.check_diversification(tickers, weights)

        assert not is_valid
        assert len(violations) > 0

    def test_build_portfolio(self, temp_db_with_prices):
        """Test de construcción de portfolio."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2', 'TEST3']
        weights = builder.build_portfolio(tickers, enforce_limits=False)

        assert isinstance(weights, dict)
        assert len(weights) == 3
        assert abs(sum(weights.values()) - 1.0) < 0.001

    def test_simulate_portfolio(self, temp_db_with_prices):
        """Test de simulación de portfolio."""
        builder = PortfolioBuilder(db_path=temp_db_with_prices)
        tickers = ['TEST1', 'TEST2']
        weights = {'TEST1': 0.5, 'TEST2': 0.5}

        results, metrics = builder.simulate_portfolio(
            tickers,
            weights,
            initial_capital=100000,
            rebalance_freq=10
        )

        assert isinstance(results, pd.DataFrame)
        assert 'value' in results.columns
        assert len(results) > 0

        assert isinstance(metrics, PortfolioMetrics)
        assert hasattr(metrics, 'total_return')
        assert hasattr(metrics, 'annualized_return')
        assert hasattr(metrics, 'volatility')
        assert hasattr(metrics, 'sharpe_ratio')

    def test_portfolio_metrics_dataclass(self):
        """Test de creación de PortfolioMetrics."""
        metrics = PortfolioMetrics(
            total_return=0.15,
            annualized_return=0.12,
            volatility=0.18,
            sharpe_ratio=0.67,
            max_drawdown=-0.10,
            winning_days_pct=0.55,
            final_value=115000.0
        )

        assert metrics.total_return == 0.15
        assert metrics.annualized_return == 0.12
        assert metrics.volatility == 0.18
        assert metrics.sharpe_ratio == 0.67
        assert metrics.max_drawdown == -0.10
        assert metrics.winning_days_pct == 0.55
        assert metrics.final_value == 115000.0
