"""
Dashboard Principal - Análisis Cuantitativo de Acciones
Aplicación web interactiva con Streamlit
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import sqlite3

from config import DB_PATH, SP500_TICKERS, EUROPEAN_TICKERS
from screener import StockScreener
from data_collector import DataCollector

# Configuración de la página
st.set_page_config(
    page_title="Quant Analysis Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para hacer el dashboard más atractivo
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .stMetric {
        background-color: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header">📈 Análisis Cuantitativo de Acciones</h1>', unsafe_allow_html=True)
st.markdown("---")

# Función para cargar datos
@st.cache_data(ttl=3600)  # Cache por 1 hora
def load_market_data():
    """Cargar datos del mercado desde la base de datos"""
    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            # Datos generales
            stocks = pd.read_sql_query("SELECT * FROM stocks", conn)

            # Últimas fechas
            last_price_date = pd.read_sql_query(
                "SELECT MAX(date) as last_date FROM prices", conn
            )['last_date'][0]

            last_fundamental_date = pd.read_sql_query(
                "SELECT MAX(date) as last_date FROM fundamentals", conn
            )['last_date'][0]

            # Contar registros
            price_count = pd.read_sql_query("SELECT COUNT(*) as count FROM prices", conn)['count'][0]
            fundamental_count = pd.read_sql_query("SELECT COUNT(*) as count FROM fundamentals", conn)['count'][0]

            return stocks, last_price_date, last_fundamental_date, price_count, fundamental_count
    except Exception as e:
        st.error(f"Error cargando datos: {str(e)}")
        return None, None, None, 0, 0

# Cargar datos
stocks, last_price_date, last_fundamental_date, price_count, fundamental_count = load_market_data()

# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/stock-market.png", width=80)
    st.title("📊 Navegación")
    st.markdown("---")

    st.subheader("🔄 Estado del Sistema")
    if stocks is not None:
        st.success(f"✅ {len(stocks)} acciones monitoreadas")
        st.info(f"📅 Última actualización: {last_price_date}")
    else:
        st.error("❌ No hay datos disponibles")

    st.markdown("---")
    st.subheader("⚙️ Acciones Rápidas")
    if st.button("🔄 Actualizar Datos", use_container_width=True):
        with st.spinner("Actualizando datos..."):
            try:
                collector = DataCollector()
                collector.update_data()
                collector.close()
                st.success("✅ Datos actualizados!")
                st.cache_data.clear()
                st.rerun()
            except Exception as e:
                st.error(f"Error: {str(e)}")

    st.markdown("---")
    st.markdown("### 📚 Páginas Disponibles")
    st.markdown("""
    - 🏠 **Home** - Resumen general
    - 📊 **Market Overview** - Vista del mercado
    - 🔍 **Stock Screener** - Filtrar acciones
    - 💼 **Portfolio Builder** - Construir portfolio
    - 📈 **Stock Analysis** - Análisis individual
    - 🔄 **Strategy Comparison** - Comparar estrategias
    """)

# Main content
if stocks is not None:
    # KPIs principales
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="📊 Total Acciones",
            value=f"{len(stocks)}",
            delta=f"{len(SP500_TICKERS)} USA + {len(EUROPEAN_TICKERS)} Europa"
        )

    with col2:
        st.metric(
            label="💹 Registros de Precios",
            value=f"{price_count:,}",
            delta="Últimos 5 años"
        )

    with col3:
        st.metric(
            label="📋 Métricas Fundamentales",
            value=f"{fundamental_count}",
            delta=f"Actualizado: {last_fundamental_date}"
        )

    with col4:
        us_count = len(stocks[stocks['market'] == 'US'])
        eu_count = len(stocks[stocks['market'] == 'Europe'])
        st.metric(
            label="🌍 Distribución Mercados",
            value=f"{us_count}/{eu_count}",
            delta="USA/Europa"
        )

    st.markdown("---")

    # Sección de resumen
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🎯 Top Sectores")
        sector_counts = stocks['sector'].value_counts().head(10)

        fig = px.bar(
            x=sector_counts.values,
            y=sector_counts.index,
            orientation='h',
            labels={'x': 'Número de Acciones', 'y': 'Sector'},
            title="Distribución por Sector",
            color=sector_counts.values,
            color_continuous_scale='Blues'
        )
        fig.update_layout(
            showlegend=False,
            height=400,
            xaxis_title="Número de Acciones",
            yaxis_title="Sector"
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🌍 Distribución por Mercado")
        market_counts = stocks['market'].value_counts()

        fig = px.pie(
            values=market_counts.values,
            names=market_counts.index,
            title="USA vs Europa",
            color_discrete_sequence=['#667eea', '#764ba2']
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Quick Screener Preview
    st.subheader("🔍 Vista Rápida - Top Acciones")

    try:
        screener = StockScreener()
        top_stocks = screener.combined_score(top_n=10)

        if not top_stocks.empty:
            # Formatear la tabla
            display_df = top_stocks[['ticker', 'name', 'sector', 'market', 'combined_score']].copy()
            display_df['combined_score'] = display_df['combined_score'].apply(lambda x: f"{x:.4f}")
            display_df.columns = ['Ticker', 'Nombre', 'Sector', 'Mercado', 'Score']

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

            # Gráfico de scores
            fig = px.bar(
                top_stocks.head(10),
                x='ticker',
                y='combined_score',
                title='Top 10 Acciones por Combined Score',
                labels={'ticker': 'Ticker', 'combined_score': 'Combined Score'},
                color='combined_score',
                color_continuous_scale='Viridis'
            )
            fig.update_layout(showlegend=False, height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No hay suficientes datos para el screening")

    except Exception as e:
        st.error(f"Error en screening: {str(e)}")

    st.markdown("---")

    # Call to action
    col1, col2, col3 = st.columns(3)

    with col1:
        st.info("### 🔍 Stock Screener\nFiltra acciones con criterios personalizados")
        if st.button("Ir al Screener →", use_container_width=True):
            st.switch_page("pages/2_🔍_Stock_Screener.py")

    with col2:
        st.success("### 💼 Portfolio Builder\nConstruye tu portfolio ideal")
        if st.button("Construir Portfolio →", use_container_width=True):
            st.switch_page("pages/3_💼_Portfolio_Builder.py")

    with col3:
        st.warning("### 📈 Stock Analysis\nAnaliza acciones individuales")
        if st.button("Analizar Acciones →", use_container_width=True):
            st.switch_page("pages/4_📈_Stock_Analysis.py")

else:
    st.error("""
    ### ⚠️ No hay datos disponibles

    Por favor ejecuta primero:
    ```bash
    python data_collector.py
    ```

    O usa el botón "Actualizar Datos" en la barra lateral.
    """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 2rem 0;'>
    <p><strong>Quant Analysis Dashboard</strong> | Desarrollado con ❤️ usando Streamlit</p>
    <p>Datos actualizados automáticamente | Última actualización: {}</p>
</div>
""".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")), unsafe_allow_html=True)
