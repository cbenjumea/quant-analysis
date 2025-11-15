# 📊 Guía del Dashboard de Análisis Cuantitativo

## 🚀 Acceso al Dashboard

El dashboard está corriendo en: **http://localhost:8501**

Para detener el dashboard:
```bash
# Buscar el proceso
ps aux | grep streamlit

# Matar el proceso (reemplaza PID con el número del proceso)
kill PID
```

Para reiniciar el dashboard:
```bash
cd /Users/christianbenjumeaulfsparre/quant-analysis
source venv/bin/activate
streamlit run app.py
```

---

## 📱 Páginas Disponibles

### 🏠 Home (app.py)
**Resumen General del Sistema**
- KPIs principales: Total de acciones, registros de precios, métricas fundamentales
- Distribución por sectores (gráfico de barras)
- Distribución por mercado (USA vs Europa)
- Vista rápida de Top 10 acciones por Combined Score
- Navegación rápida a otras páginas

**Cuándo usar:** Para tener una vista general del estado del sistema y los datos disponibles.

---

### 📊 Market Overview
**Vista General del Mercado**

**Características:**
- Filtros por mercado (USA/Europa) y sector
- Métricas medianas: P/E Ratio, ROE, Dividend Yield
- Histogramas de distribución de P/E y ROE
- Análisis agregado por sector
- Scatter plot: P/E vs ROE (tamaño = market cap)
- Tabla completa de acciones con métricas fundamentales
- Exportación a CSV

**Cuándo usar:** Para entender el panorama general del mercado y comparar sectores.

---

### 🔍 Stock Screener
**Filtrado Interactivo de Acciones**

**5 Estrategias Disponibles:**

1. **🎯 Combined Score** (Recomendado)
   - Combina Value (35%) + Momentum (35%) + Quality (30%)
   - Enfoque balanceado

2. **💎 Value Strategy**
   - P/E Ratio bajo
   - P/B Ratio bajo
   - ROE alto
   - Dividend Yield atractivo

3. **🚀 Momentum Strategy**
   - Retornos positivos 6M y 3M
   - Cerca de máximos de 52 semanas
   - Fuerte tendencia alcista

4. **⭐ Quality Strategy**
   - ROE alto
   - Deuda controlada (Debt/Equity bajo)
   - Crecimiento de ingresos sostenido

5. **🔧 Custom Filter**
   - Ajusta manualmente todos los parámetros
   - Combina criterios de las 3 estrategias

**Características:**
- Sliders interactivos para ajustar parámetros
- Selector de número de resultados (5-50)
- Gráfico de barras con scores
- Distribución por mercado y sector
- Tabla detallada con todos los scores
- Exportación a CSV
- **Botón "Crear Portfolio"** → envía acciones seleccionadas al Portfolio Builder

**Cuándo usar:** Para descubrir oportunidades de inversión según tus criterios.

---

### 💼 Portfolio Builder
**Construcción y Análisis de Portfolios**

**3 Métodos de Selección:**
1. **Manual:** Selecciona acciones individualmente
2. **Desde Screener:** Usa las acciones del Stock Screener
3. **Top Combined Score:** Carga automáticamente las mejores N acciones

**3 Estrategias de Ponderación:**
1. **Equal Weight:** Peso igual para todas (1/N)
2. **Market Cap:** Peso proporcional a capitalización de mercado
3. **Risk Parity:** Peso inversamente proporcional a volatilidad

**Métricas Calculadas:**
- Valor Final del Portfolio
- Retorno Total y Anualizado
- Volatilidad (desviación estándar)
- Sharpe Ratio (retorno ajustado por riesgo)
- Max Drawdown (peor caída)

**Visualizaciones:**
- Evolución temporal del valor del portfolio
- Pie chart de distribución de pesos
- Gráfico de drawdown
- Diversificación por sector

**Advertencias:**
- Concentración por sector (>30%)
- Concentración individual (>20%)
- Número mínimo de acciones (<5)

**Exportación:**
- Composición del portfolio (CSV)
- Histórico de rendimiento (CSV)

**Cuándo usar:** Para construir y evaluar tu estrategia de inversión.

---

### 📈 Stock Analysis
**Análisis Individual de Acciones**

**Características:**
- Selector de cualquier acción del universo
- **Gráfico de Candlestick** con:
  - OHLC (Open, High, Low, Close)
  - Media móvil de 50 días
  - Media móvil de 200 días
- **Métricas Fundamentales:**
  - P/E Ratio, P/B Ratio
  - ROE, Dividend Yield
  - Debt/Equity, Current Ratio
  - Revenue Growth, PEG Ratio
- **Estadísticas de Precio:**
  - Precio actual
  - Máximo y mínimo de 52 semanas
  - % del máximo

**Cuándo usar:** Para análisis profundo de una acción específica antes de invertir.

---

### 🔄 Strategy Comparison
**Comparación de Estrategias de Inversión**

**Compara 4 Estrategias:**
- Value
- Momentum
- Quality
- Combined Score

**Para cada estrategia:**
- Selecciona automáticamente las mejores N acciones
- Construye un portfolio con la ponderación elegida
- Simula rendimiento histórico con rebalanceo trimestral

**Métricas Comparadas:**
- Retorno Total y Anualizado
- Volatilidad
- Sharpe Ratio
- Max Drawdown

**Visualizaciones:**
- Evolución temporal de las 4 estrategias
- Scatter plot: Retorno vs Riesgo
- Comparación de Sharpe Ratios
- Comparación de Drawdowns
- Composición de cada estrategia

**Exportación:**
- Tabla comparativa (CSV)
- Evolución combinada (CSV)

**Cuándo usar:** Para decidir qué estrategia se adapta mejor a tu perfil de riesgo.

---

## 💡 Flujo de Trabajo Recomendado

### Para Inversores Value:
1. **Market Overview** → Identifica sectores infravalorados
2. **Stock Screener** (Value) → Filtra acciones con P/E y P/B bajos
3. **Stock Analysis** → Analiza fundamentales de cada acción
4. **Portfolio Builder** → Construye portfolio con Equal Weight
5. **Strategy Comparison** → Valida que Value funciona en tu horizonte

### Para Inversores Growth:
1. **Stock Screener** (Momentum) → Busca acciones con tendencia alcista
2. **Stock Analysis** → Verifica que los fundamentales son sólidos
3. **Portfolio Builder** → Construye con Risk Parity para controlar volatilidad
4. **Strategy Comparison** → Compara Momentum vs Combined

### Para Inversores Balanceados:
1. **Stock Screener** (Combined Score) → Mejores acciones balanceadas
2. **Portfolio Builder** (Top Combined Score) → Portfolio automático
3. **Strategy Comparison** → Verifica que Combined supera a otras
4. **Stock Analysis** → Deep dive en top holdings

---

## 🔄 Actualización de Datos

Los datos se actualizan automáticamente de **Lunes a Viernes a las 6 PM** vía cron job.

Para actualizar manualmente:
```bash
cd /Users/christianbenjumeaulfsparre/quant-analysis
source venv/bin/activate
python -c "from data_collector import DataCollector; c = DataCollector(); c.update_data(); c.close()"
```

O usa el botón **"Actualizar Datos"** en la barra lateral del dashboard.

---

## ⚠️ Consideraciones Importantes

1. **Los datos históricos son limitados:** yfinance puede tener gaps o datos faltantes
2. **Los fundamentales no son real-time:** Se actualizan trimestralmente
3. **El backtesting asume rebalanceo trimestral:** Puede diferir de la realidad
4. **No considera costos de transacción:** Spreads, comisiones, impuestos
5. **Rendimiento pasado NO garantiza rendimiento futuro**

---

## 📚 Métricas Clave Explicadas

### Sharpe Ratio
- Mide retorno ajustado por riesgo
- Fórmula: (Retorno - Risk-free rate) / Volatilidad
- **>1.0:** Bueno | **>2.0:** Muy bueno | **>3.0:** Excelente

### Max Drawdown
- Peor caída desde un máximo histórico
- **-10% a -20%:** Moderado | **-20% a -40%:** Severo | **>-40%:** Extremo

### Volatilidad
- Desviación estándar de retornos anualizados
- **<15%:** Bajo riesgo | **15-25%:** Riesgo medio | **>25%:** Alto riesgo

### P/E Ratio (Price-to-Earnings)
- Precio / Ganancias por acción
- **<15:** Infravalorado | **15-25:** Justo | **>25:** Sobrevalorado

### ROE (Return on Equity)
- Rentabilidad sobre patrimonio
- **>15%:** Bueno | **>20%:** Excelente

---

## 🛠️ Troubleshooting

### El dashboard no carga
```bash
# Verifica que Streamlit esté corriendo
ps aux | grep streamlit

# Si no está corriendo, lánzalo de nuevo
streamlit run app.py
```

### Error "No hay datos disponibles"
```bash
# Actualiza los datos manualmente
python data_collector.py
```

### El screener no devuelve resultados
- Relaja los filtros (aumenta máximos, reduce mínimos)
- Verifica que hay datos fundamentales en la DB

### Errores de cálculo en Portfolio Builder
- Asegúrate de seleccionar al menos 5 acciones
- Verifica que las acciones tienen datos de precios históricos

---

## 📞 Soporte

Para reportar bugs o sugerir mejoras, consulta el README.md principal del proyecto.

---

**¡Feliz inversión! 📈💰**
