# Guía de Inicio Rápido

Esta guía te ayudará a comenzar con el proyecto de análisis cuantitativo en menos de 10 minutos.

## Instalación Rápida

### 1. Configurar el Entorno

```bash
# Crear entorno virtual
python3.11 -m venv venv

# Activar entorno virtual
source venv/bin/activate  # macOS/Linux
# o en Windows:
# venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt
```

### 2. Primera Ejecución

#### Opción A: Pipeline Completo (Recomendado para primera vez)

Ejecuta todo el proceso de análisis:

```bash
python main.py
```

Este comando hará:
1. Descargará 5 años de datos históricos para 80 acciones (puede tomar 15-30 minutos)
2. Descargará métricas fundamentales actuales
3. Ejecutará las 3 estrategias de screening
4. Construirá un portfolio con las top 10 acciones
5. Simulará el rendimiento histórico
6. Guardará todos los resultados en `/data/`

**Nota**: La primera ejecución es la más lenta. Las siguientes serán mucho más rápidas.

#### Opción B: Solo Actualización (Ejecuciones Posteriores)

Para actualizar solo los datos recientes (mucho más rápido):

```bash
python main.py --update-only
```

#### Opción C: Solo Análisis (Sin Descargar Datos)

Si ya tienes datos descargados:

```bash
python main.py --skip-data
```

### 3. Ver Resultados

Los resultados se guardan automáticamente en `/data/`:

```bash
ls data/
# Verás archivos como:
# - stocks.db (base de datos SQLite)
# - top_stocks_YYYYMMDD_HHMMSS.csv (resultados de screening)
# - portfolio_results_YYYYMMDD_HHMMSS.csv (rendimiento del portfolio)
```

### 4. Análisis Visual con Jupyter

Abre el notebook para visualizaciones interactivas:

```bash
jupyter notebook notebooks/analysis.ipynb
```

El notebook incluye:
- Gráficos de distribución de métricas
- Análisis por sectores
- Comparación de estrategias
- Evolución del portfolio
- Análisis de correlaciones

### 5. Ejecutar Tests

Verifica que todo funciona correctamente:

```bash
pytest tests/ -v
```

## Comandos Útiles

### Personalizar el Pipeline

```bash
# Portfolio con 20 acciones (en vez de 10 por defecto)
python main.py --top-n 20

# Obtener top 30 en screening (en vez de 20)
python main.py --screening-top 30

# Combinar opciones
python main.py --update-only --top-n 15
```

### Uso Programático

#### Screening Individual

```python
from screener import StockScreener

screener = StockScreener()

# Value screening
value_stocks = screener.value_screen()
print(value_stocks.head(10))

# Top 20 combined score
top_stocks = screener.combined_score(top_n=20)
print(top_stocks[['ticker', 'name', 'combined_score']])
```

#### Construir Portfolio Personalizado

```python
from portfolio_builder import PortfolioBuilder

# Definir tus propias acciones
my_tickers = ['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'META']

builder = PortfolioBuilder()

# Equal weight
weights_eq = builder.build_portfolio(my_tickers, weighting_strategy='equal')

# Market cap weighted
weights_mc = builder.build_portfolio(my_tickers, weighting_strategy='market_cap')

# Simular
results, metrics = builder.simulate_portfolio(my_tickers, weights_eq)
print(f"Retorno: {metrics.total_return:.2%}")
print(f"Sharpe: {metrics.sharpe_ratio:.2f}")
```

#### Actualizar Datos Manualmente

```python
from data_collector import DataCollector

collector = DataCollector()

# Actualizar solo algunos tickers
collector.update_data(
    tickers=['AAPL', 'MSFT', 'GOOGL'],
    update_prices=True,
    update_fundamentals=True
)
```

## Troubleshooting

### Error: "No module named 'yfinance'"

```bash
# Asegúrate de estar en el entorno virtual
source venv/bin/activate
pip install -r requirements.txt
```

### Error: Rate Limiting de Yahoo Finance

Si ves errores de "Too Many Requests":

```python
# En data_collector.py, aumenta el sleep time:
time.sleep(1.0)  # En vez de 0.5
```

O ejecuta en múltiples sesiones con menos tickers.

### Base de Datos Corrupta

Si tienes problemas con la base de datos:

```bash
# Eliminar y recrear
rm data/stocks.db
python data_collector.py
```

### Sin Datos Fundamentales

Algunos tickers pueden no tener todos los fundamentales. Esto es normal. El código maneja datos faltantes automáticamente.

## Próximos Pasos

1. **Personalizar Parámetros**: Edita `config.py` para ajustar los umbrales de screening
2. **Añadir Tickers**: Agrega tus propios tickers favoritos a `config.py`
3. **Crear Estrategias**: Modifica `screener.py` para implementar tus propias estrategias
4. **Optimizar Portfolio**: Implementa optimización de Markowitz en `portfolio_builder.py`
5. **Automatizar**: Configura un cron job para actualizar datos diariamente

## Estructura de Archivos Generados

```
data/
├── stocks.db                              # Base de datos SQLite principal
├── top_stocks_20250115_143022.csv         # Resultados de screening
└── portfolio_results_20250115_143045.csv  # Simulación de portfolio
```

## Recursos Adicionales

- Ver `README.md` para documentación completa
- Tests en `/tests/` para ejemplos de uso
- Configuración en `config.py`

## Ayuda

Si encuentras problemas:

1. Verifica que Python 3.11+ está instalado: `python --version`
2. Asegúrate de estar en el entorno virtual
3. Revisa los logs en `/logs/quant_analysis.log`
4. Ejecuta los tests: `pytest tests/ -v`

---

**¡Listo!** Ya puedes empezar a analizar acciones con estrategias cuantitativas profesionales.
