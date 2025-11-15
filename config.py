"""
Configuración del proyecto de análisis cuantitativo.

Este módulo contiene todos los parámetros de configuración, incluyendo:
- Listas de tickers de S&P500 y mercados europeos
- Parámetros para estrategias de screening
- Configuración de base de datos SQLite
"""

from pathlib import Path
from typing import Dict, List, Any

# Directorios del proyecto
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "stocks.db"
LOGS_DIR = PROJECT_ROOT / "logs"

# Crear directorios si no existen
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# ============================================================================
# TICKERS
# ============================================================================

# Top 50 tickers del S&P 500
SP500_TICKERS: List[str] = [
    # Tecnología
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "AVGO", "ORCL", "ADBE",
    "CRM", "CSCO", "ACN", "AMD", "IBM", "INTC", "QCOM", "TXN", "INTU", "NOW",
    # Financiero
    "JPM", "BAC", "WFC", "MS", "GS", "BLK", "C", "SCHW", "AXP", "USB",
    # Salud
    "UNH", "JNJ", "LLY", "ABBV", "MRK", "TMO", "ABT", "PFE", "DHR", "AMGN",
    # Consumo
    "WMT", "HD", "PG", "KO", "PEP", "COST", "MCD", "NKE", "DIS", "SBUX"
]

# Top 30 tickers europeos
EUROPEAN_TICKERS: List[str] = [
    # Alemania
    "SAP.DE", "SIE.DE", "ALV.DE", "DTE.DE", "MBG.DE", "VOW3.DE", "BAS.DE", "BAYN.DE",
    # Holanda
    "ASML.AS", "HEIA.AS", "PHIA.AS", "INGA.AS", "ADYEN.AS",
    # Francia
    "MC.PA", "OR.PA", "SAN.PA", "TTE.PA", "AIR.PA", "BNP.PA", "SU.PA", "RMS.PA",
    # Reino Unido
    "SHEL.L", "AZN.L", "HSBA.L", "GSK.L", "BP.L", "DGE.L", "ULVR.L",
    # Suiza
    "NESN.SW", "NOVN.SW", "ROG.SW"
]

# Todos los tickers combinados
ALL_TICKERS: List[str] = SP500_TICKERS + EUROPEAN_TICKERS

# ============================================================================
# PARÁMETROS DE DESCARGA DE DATOS
# ============================================================================

# Periodo histórico para descargar (años)
HISTORICAL_YEARS: int = 5

# Intervalo de datos
DATA_INTERVAL: str = "1d"  # Diario

# ============================================================================
# PARÁMETROS DE ESTRATEGIAS
# ============================================================================

# Value Screening Strategy
VALUE_PARAMS: Dict[str, Any] = {
    "max_pe_ratio": 15.0,
    "max_pb_ratio": 2.0,
    "min_roe": 0.15,  # 15%
    "min_dividend_yield": 0.02,  # 2%
}

# Momentum Screening Strategy
MOMENTUM_PARAMS: Dict[str, Any] = {
    "min_return_6m": 0.20,  # 20% en 6 meses
    "min_return_3m": 0.10,  # 10% en 3 meses
    "min_return_1m": 0.05,  # 5% en 1 mes
    "max_distance_from_52w_high": 0.10,  # Máximo 10% por debajo del máximo de 52 semanas
}

# Quality Screening Strategy
QUALITY_PARAMS: Dict[str, Any] = {
    "min_roe": 0.20,  # 20%
    "max_debt_to_equity": 0.5,
    "min_revenue_growth": 0.10,  # 10%
    "min_current_ratio": 1.5,
}

# Combined Score Weights
COMBINED_SCORE_WEIGHTS: Dict[str, float] = {
    "value": 0.35,
    "momentum": 0.35,
    "quality": 0.30,
}

# Número de acciones en el top ranking
TOP_N_STOCKS: int = 20

# ============================================================================
# PARÁMETROS DE PORTFOLIO
# ============================================================================

# Estrategia de ponderación
WEIGHTING_STRATEGY: str = "equal"  # "equal", "market_cap", "risk_parity"

# Frecuencia de rebalanceo (en días de trading)
REBALANCE_FREQUENCY: int = 63  # Aproximadamente trimestral (3 meses)

# Capital inicial para simulación
INITIAL_CAPITAL: float = 100000.0

# Límites de diversificación
MAX_POSITION_SIZE: float = 0.10  # Máximo 10% por posición
MIN_POSITION_SIZE: float = 0.02  # Mínimo 2% por posición
MAX_SECTOR_ALLOCATION: float = 0.30  # Máximo 30% por sector

# ============================================================================
# CONFIGURACIÓN DE BASE DE DATOS
# ============================================================================

# Schema de la base de datos
DB_SCHEMA: Dict[str, str] = {
    "stocks": """
        CREATE TABLE IF NOT EXISTS stocks (
            ticker TEXT PRIMARY KEY,
            name TEXT,
            sector TEXT,
            industry TEXT,
            market TEXT,
            market_cap REAL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """,
    "prices": """
        CREATE TABLE IF NOT EXISTS prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            date DATE NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            adj_close REAL,
            volume INTEGER,
            FOREIGN KEY (ticker) REFERENCES stocks(ticker),
            UNIQUE(ticker, date)
        )
    """,
    "fundamentals": """
        CREATE TABLE IF NOT EXISTS fundamentals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            date DATE NOT NULL,
            pe_ratio REAL,
            pb_ratio REAL,
            roe REAL,
            roa REAL,
            debt_to_equity REAL,
            current_ratio REAL,
            revenue_growth REAL,
            earnings_growth REAL,
            dividend_yield REAL,
            peg_ratio REAL,
            FOREIGN KEY (ticker) REFERENCES stocks(ticker),
            UNIQUE(ticker, date)
        )
    """,
}

# Indices para mejorar rendimiento
DB_INDICES: List[str] = [
    "CREATE INDEX IF NOT EXISTS idx_prices_ticker ON prices(ticker)",
    "CREATE INDEX IF NOT EXISTS idx_prices_date ON prices(date)",
    "CREATE INDEX IF NOT EXISTS idx_fundamentals_ticker ON fundamentals(ticker)",
    "CREATE INDEX IF NOT EXISTS idx_fundamentals_date ON fundamentals(date)",
]

# ============================================================================
# CONFIGURACIÓN DE LOGGING
# ============================================================================

LOGGING_CONFIG: Dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "INFO",
            "formatter": "default",
            "stream": "ext://sys.stdout",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "DEBUG",
            "formatter": "default",
            "filename": str(LOGS_DIR / "quant_analysis.log"),
            "maxBytes": 10485760,  # 10MB
            "backupCount": 5,
        },
    },
    "root": {
        "level": "DEBUG",
        "handlers": ["console", "file"],
    },
}

# ============================================================================
# MAPEO DE SECTORES
# ============================================================================

SECTOR_MAPPING: Dict[str, str] = {
    # Este mapeo se actualizará dinámicamente al descargar datos
    # Aquí solo valores por defecto
}
