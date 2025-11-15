# Análisis Cuantitativo de Acciones USA y Europa

Proyecto de análisis cuantitativo para screening y construcción de portfolios de acciones de mercados USA (S&P 500) y Europa, utilizando múltiples estrategias de inversión.

## Características

- **Recolección de Datos**: Descarga automática de datos históricos y fundamentales usando yfinance
- **Base de Datos SQLite**: Almacenamiento eficiente de precios y métricas fundamentales
- **Múltiples Estrategias de Screening**:
  - **Value Screen**: Acciones infravaloradas (P/E, P/B, ROE, dividend yield)
  - **Momentum Screen**: Acciones con fuerte tendencia alcista (retornos 1M/3M/6M)
  - **Quality Screen**: Empresas de alta calidad financiera (ROE, debt/equity, revenue growth)
  - **Combined Score**: Ranking multi-factor con pesos configurables
- **Construcción de Portfolios**: Diversificación por sectores con múltiples estrategias de ponderación
- **Simulación de Rendimiento**: Backtesting con rebalanceo trimestral
- **Análisis Visual**: Notebook Jupyter con visualizaciones y correlaciones
- **Tests Automatizados**: Suite de tests con pytest

## Requisitos

- Python 3.11+
- Ver `requirements.txt` para todas las dependencias

## Instalación

1. Clonar o descargar el proyecto:
```bash
cd quant-analysis
```

2. Crear entorno virtual (recomendado):
```bash
python3.11 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. Instalar dependencias:
```bash
pip install -r requirements.txt
```

## Estructura del Proyecto

```
quant-analysis/
│
├── config.py                 # Configuración: tickers, parámetros, BD
├── data_collector.py         # Descarga de datos históricos y fundamentales
├── screener.py              # Estrategias de screening
├── portfolio_builder.py     # Construcción y simulación de portfolios
│
├── data/                    # Base de datos SQLite y exports
│   └── stocks.db
│
├── notebooks/               # Jupyter notebooks
│   └── analysis.ipynb      # Análisis visual y estadístico
│
├── tests/                  # Tests con pytest
│   ├── test_config.py
│   ├── test_screener.py
│   └── test_portfolio_builder.py
│
├── logs/                   # Logs de ejecución
│
├── requirements.txt        # Dependencias Python
└── README.md              # Este archivo
```

## Uso

### 1. Recolección de Datos

Primero, descarga los datos históricos y fundamentales:

```bash
python data_collector.py
```

Este proceso puede tomar varios minutos dependiendo de la conexión a internet. Descarga:
- 5 años de datos históricos de precios
- Métricas fundamentales actuales
- Información de empresas (sector, industria, market cap)

Para actualizar solo los datos más recientes:

```python
from data_collector import DataCollector

collector = DataCollector()
collector.update_data()  # Actualiza últimos 30 días + fundamentales
```

### 2. Ejecutar Screening

Ejecuta las estrategias de screening:

```bash
python screener.py
```

Esto mostrará:
- Top 10 acciones de cada estrategia (Value, Momentum, Quality)
- Top 20 acciones del Combined Score
- Exporta resultados a CSV en `/data/`

Uso programático:

```python
from screener import StockScreener

screener = StockScreener()

# Estrategia individual
value_stocks = screener.value_screen()
print(value_stocks.head(10))

# Combined score
top_stocks = screener.combined_score(top_n=20)
top_stocks.to_csv('data/my_top_picks.csv', index=False)
```

### 3. Construir Portfolio

Construye y simula un portfolio:

```bash
python portfolio_builder.py
```

O programáticamente:

```python
from portfolio_builder import PortfolioBuilder
from screener import StockScreener

# Obtener top acciones
screener = StockScreener()
top_stocks = screener.combined_score(top_n=10)
tickers = top_stocks['ticker'].tolist()

# Construir portfolio
builder = PortfolioBuilder()
weights = builder.build_portfolio(tickers, weighting_strategy='equal')

# Simular rendimiento
results, metrics = builder.simulate_portfolio(
    tickers,
    weights,
    initial_capital=100000,
    rebalance_freq=63  # Trimestral
)

print(f"Retorno Total: {metrics.total_return:.2%}")
print(f"Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
```

### 4. Análisis Visual

Abre el notebook de Jupyter:

```bash
jupyter notebook notebooks/analysis.ipynb
```

El notebook incluye:
- Distribución de métricas fundamentales
- Análisis por sectores
- Comparación de estrategias
- Matriz de correlaciones
- Visualización de rendimiento del portfolio
- Análisis de drawdown

### 5. Ejecutar Tests

```bash
pytest tests/ -v
```

Para ver cobertura:

```bash
pytest tests/ --cov=. --cov-report=html
```

## Configuración

Todos los parámetros son configurables en `config.py`:

### Tickers
- `SP500_TICKERS`: 50 principales tickers del S&P 500
- `EUROPEAN_TICKERS`: 30 tickers europeos
- Fácilmente extensible a más mercados

### Parámetros de Estrategias

**Value Screen:**
```python
VALUE_PARAMS = {
    "max_pe_ratio": 15.0,
    "max_pb_ratio": 2.0,
    "min_roe": 0.15,
    "min_dividend_yield": 0.02,
}
```

**Momentum Screen:**
```python
MOMENTUM_PARAMS = {
    "min_return_6m": 0.20,
    "min_return_3m": 0.10,
    "min_return_1m": 0.05,
    "max_distance_from_52w_high": 0.10,
}
```

**Quality Screen:**
```python
QUALITY_PARAMS = {
    "min_roe": 0.20,
    "max_debt_to_equity": 0.5,
    "min_revenue_growth": 0.10,
    "min_current_ratio": 1.5,
}
```

### Portfolio

```python
WEIGHTING_STRATEGY = "equal"  # 'equal', 'market_cap', 'risk_parity'
REBALANCE_FREQUENCY = 63      # Días de trading (trimestral)
INITIAL_CAPITAL = 100000.0
MAX_POSITION_SIZE = 0.10      # Máximo 10% por posición
MAX_SECTOR_ALLOCATION = 0.30   # Máximo 30% por sector
```

## Métricas Disponibles

### Fundamentales
- P/E Ratio (Price to Earnings)
- P/B Ratio (Price to Book)
- ROE (Return on Equity)
- ROA (Return on Assets)
- Debt to Equity
- Current Ratio
- Revenue Growth
- Earnings Growth
- Dividend Yield
- PEG Ratio

### Técnicas
- Retornos históricos (1M, 3M, 6M)
- Volatilidad
- Distancia a máximos de 52 semanas

### Portfolio
- Retorno Total
- Retorno Anualizado
- Volatilidad Anualizada
- Sharpe Ratio
- Maximum Drawdown
- Porcentaje de Días Ganadores

## Ejemplos de Uso

### Screening Personalizado

```python
from screener import StockScreener
import pandas as pd

screener = StockScreener()

# Value screen con filtros más estrictos
value_stocks = screener.value_screen(min_data_quality=0.8)
strict_value = value_stocks[
    (value_stocks['pe_ratio'] < 12) &
    (value_stocks['dividend_yield'] > 0.03)
]

print(f"Acciones de valor estricto: {len(strict_value)}")
```

### Portfolio Multi-Estrategia

```python
from portfolio_builder import PortfolioBuilder
from screener import StockScreener

screener = StockScreener()

# Obtener acciones de diferentes estrategias
value_tickers = screener.value_screen()['ticker'].head(5).tolist()
momentum_tickers = screener.momentum_screen()['ticker'].head(5).tolist()

# Combinar
mixed_tickers = list(set(value_tickers + momentum_tickers))

# Construir portfolio
builder = PortfolioBuilder()
weights = builder.build_portfolio(mixed_tickers, weighting_strategy='market_cap')

# Verificar diversificación
is_valid, violations = builder.check_diversification(mixed_tickers, weights)
if not is_valid:
    print("Advertencias de diversificación:")
    for v in violations:
        print(f"  - {v}")
```

## Actualización de Datos

Para mantener los datos actualizados, se recomienda ejecutar periódicamente:

```python
from data_collector import DataCollector

collector = DataCollector()
collector.update_data(
    update_prices=True,       # Actualizar precios recientes
    update_fundamentals=True  # Actualizar fundamentales
)
```

## Limitaciones y Consideraciones

1. **Datos Gratuitos**: Usa yfinance que tiene limitaciones de rate limiting
2. **Datos Faltantes**: No todas las acciones tienen todos los fundamentales disponibles
3. **Retrasos**: Los datos pueden tener hasta 1 día de retraso
4. **Backtesting**: Las simulaciones usan precios ajustados históricos sin considerar costos de transacción
5. **No es Asesoría Financiera**: Este proyecto es solo para fines educativos

## Contribuciones

Sugerencias de mejoras:
- [ ] Añadir más mercados (Asia, LatAm)
- [ ] Implementar optimización de portfolio (Markowitz, Black-Litterman)
- [ ] Añadir análisis técnico (RSI, MACD, Bollinger Bands)
- [ ] Integrar costos de transacción en simulaciones
- [ ] Dashboard interactivo con Streamlit/Dash
- [ ] Alertas automáticas por email/Telegram

## Licencia

Este proyecto es de código abierto para fines educativos.

## Disclaimer

**IMPORTANTE**: Este proyecto es únicamente para fines educativos y de investigación. No constituye asesoría financiera. Las decisiones de inversión deben tomarse con la debida diligencia y, preferiblemente, consultando con un asesor financiero profesional. El rendimiento pasado no garantiza resultados futuros.

---

**Autor**: Proyecto de Análisis Cuantitativo
**Fecha**: 2025
**Python**: 3.11+
