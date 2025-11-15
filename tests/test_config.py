"""
Tests para el módulo de configuración.
"""

import pytest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import (
    SP500_TICKERS,
    EUROPEAN_TICKERS,
    ALL_TICKERS,
    VALUE_PARAMS,
    MOMENTUM_PARAMS,
    QUALITY_PARAMS,
    DB_SCHEMA,
)


class TestConfig:
    """Tests para la configuración del proyecto."""

    def test_sp500_tickers_count(self):
        """Verificar que hay 50 tickers del S&P500."""
        assert len(SP500_TICKERS) == 50, f"Expected 50 S&P500 tickers, got {len(SP500_TICKERS)}"

    def test_european_tickers_count(self):
        """Verificar que hay 30 tickers europeos."""
        assert len(EUROPEAN_TICKERS) == 30, f"Expected 30 European tickers, got {len(EUROPEAN_TICKERS)}"

    def test_all_tickers_count(self):
        """Verificar que ALL_TICKERS combina todos los tickers."""
        assert len(ALL_TICKERS) == len(SP500_TICKERS) + len(EUROPEAN_TICKERS)

    def test_tickers_are_unique(self):
        """Verificar que no hay tickers duplicados."""
        assert len(SP500_TICKERS) == len(set(SP500_TICKERS))
        assert len(EUROPEAN_TICKERS) == len(set(EUROPEAN_TICKERS))
        assert len(ALL_TICKERS) == len(set(ALL_TICKERS))

    def test_tickers_are_strings(self):
        """Verificar que todos los tickers son strings."""
        assert all(isinstance(t, str) for t in SP500_TICKERS)
        assert all(isinstance(t, str) for t in EUROPEAN_TICKERS)

    def test_value_params_exist(self):
        """Verificar que VALUE_PARAMS tiene las claves esperadas."""
        expected_keys = {'max_pe_ratio', 'max_pb_ratio', 'min_roe', 'min_dividend_yield'}
        assert set(VALUE_PARAMS.keys()) == expected_keys

    def test_value_params_are_valid(self):
        """Verificar que los parámetros de valor son válidos."""
        assert VALUE_PARAMS['max_pe_ratio'] > 0
        assert VALUE_PARAMS['max_pb_ratio'] > 0
        assert 0 < VALUE_PARAMS['min_roe'] < 1
        assert 0 < VALUE_PARAMS['min_dividend_yield'] < 1

    def test_momentum_params_exist(self):
        """Verificar que MOMENTUM_PARAMS tiene las claves esperadas."""
        expected_keys = {'min_return_6m', 'min_return_3m', 'min_return_1m', 'max_distance_from_52w_high'}
        assert set(MOMENTUM_PARAMS.keys()) == expected_keys

    def test_momentum_params_are_valid(self):
        """Verificar que los parámetros de momentum son válidos."""
        assert MOMENTUM_PARAMS['min_return_6m'] > 0
        assert MOMENTUM_PARAMS['min_return_3m'] > 0
        assert MOMENTUM_PARAMS['min_return_1m'] >= 0
        assert 0 < MOMENTUM_PARAMS['max_distance_from_52w_high'] < 1

    def test_quality_params_exist(self):
        """Verificar que QUALITY_PARAMS tiene las claves esperadas."""
        expected_keys = {'min_roe', 'max_debt_to_equity', 'min_revenue_growth', 'min_current_ratio'}
        assert set(QUALITY_PARAMS.keys()) == expected_keys

    def test_quality_params_are_valid(self):
        """Verificar que los parámetros de calidad son válidos."""
        assert 0 < QUALITY_PARAMS['min_roe'] < 1
        assert QUALITY_PARAMS['max_debt_to_equity'] > 0
        assert QUALITY_PARAMS['min_revenue_growth'] > 0
        assert QUALITY_PARAMS['min_current_ratio'] > 0

    def test_db_schema_tables(self):
        """Verificar que el schema de BD tiene las tablas esperadas."""
        expected_tables = {'stocks', 'prices', 'fundamentals'}
        assert set(DB_SCHEMA.keys()) == expected_tables

    def test_db_schema_not_empty(self):
        """Verificar que los schemas de las tablas no están vacíos."""
        for table, schema in DB_SCHEMA.items():
            assert isinstance(schema, str)
            assert len(schema) > 0
            assert 'CREATE TABLE' in schema.upper()
