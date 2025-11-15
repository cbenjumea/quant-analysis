"""
Market Overview - Vista General del Mercado
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sqlite3
from datetime import datetime, timedelta

from config import DB_PATH

st.set_page_config(page_title="Market Overview", page_icon="📊", layout="wide")

st.title("📊 Market Overview")
st.markdown("### Vista general del mercado y análisis de métricas fundamentales")
st.markdown("---")

# Función para cargar datos
@st.cache_data(ttl=3600)
def load_overview_data():
    """Cargar datos para el overview"""
    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            # Stocks con fundamentales
            query = """
                SELECT
                    s.ticker, s.name, s.sector, s.industry, s.market, s.market_cap,
                    f.pe_ratio, f.pb_ratio, f.roe, f.roa, f.debt_to_equity,
                    f.revenue_growth, f.dividend_yield
                FROM stocks s
                LEFT JOIN (
                    SELECT f1.*
                    FROM fundamentals f1
                    INNER JOIN (
                        SELECT ticker, MAX(date) as max_date
                        FROM fundamentals
                        GROUP BY ticker
                    ) f2 ON f1.ticker = f2.ticker AND f1.date = f2.max_date
                ) f ON s.ticker = f.ticker
            """
            df = pd.read_sql_query(query, conn)
            return df
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return pd.DataFrame()

# Cargar datos
df = load_overview_data()

if not df.empty:
    # Filtros en sidebar
    st.sidebar.header("🔧 Filtros")

    # Filtro por mercado
    markets = ['Todos'] + list(df['market'].dropna().unique())
    selected_market = st.sidebar.selectbox("Mercado", markets)

    # Filtro por sector
    sectors = ['Todos'] + list(df['sector'].dropna().unique())
    selected_sector = st.sidebar.selectbox("Sector", sectors)

    # Aplicar filtros
    filtered_df = df.copy()
    if selected_market != 'Todos':
        filtered_df = filtered_df[filtered_df['market'] == selected_market]
    if selected_sector != 'Todos':
        filtered_df = filtered_df[filtered_df['sector'] == selected_sector]

    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        avg_pe = filtered_df['pe_ratio'].dropna().median()
        st.metric("P/E Ratio Mediano", f"{avg_pe:.2f}" if pd.notna(avg_pe) else "N/A")

    with col2:
        avg_roe = filtered_df['roe'].dropna().median()
        st.metric("ROE Mediano", f"{avg_roe:.2%}" if pd.notna(avg_roe) else "N/A")

    with col3:
        avg_div = filtered_df['dividend_yield'].dropna().median()
        st.metric("Dividend Yield Mediano", f"{avg_div:.2%}" if pd.notna(avg_div) else "N/A")

    with col4:
        st.metric("Acciones Filtradas", len(filtered_df))

    st.markdown("---")

    # Gráficos principales
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📈 Distribución de P/E Ratio")
        pe_data = filtered_df['pe_ratio'].dropna()
        pe_data = pe_data[(pe_data > 0) & (pe_data < 100)]  # Filtrar outliers

        if len(pe_data) > 0:
            fig = px.histogram(
                pe_data,
                nbins=30,
                labels={'value': 'P/E Ratio', 'count': 'Frecuencia'},
                color_discrete_sequence=['#667eea']
            )
            fig.add_vline(x=pe_data.median(), line_dash="dash", line_color="red",
                         annotation_text=f"Mediana: {pe_data.median():.2f}")
            fig.update_layout(showlegend=False, height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay datos de P/E disponibles")

    with col2:
        st.subheader("💰 Distribución de ROE")
        roe_data = filtered_df['roe'].dropna()
        roe_data = roe_data[(roe_data > -0.5) & (roe_data < 1.0)]

        if len(roe_data) > 0:
            fig = px.histogram(
                roe_data,
                nbins=30,
                labels={'value': 'ROE', 'count': 'Frecuencia'},
                color_discrete_sequence=['#764ba2']
            )
            fig.add_vline(x=roe_data.median(), line_dash="dash", line_color="red",
                         annotation_text=f"Mediana: {roe_data.median():.2%}")
            fig.update_layout(showlegend=False, height=300)
            fig.update_xaxes(tickformat='.0%')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay datos de ROE disponibles")

    st.markdown("---")

    # Análisis por sector
    st.subheader("🎯 Análisis por Sector")

    if selected_market != 'Todos':
        sector_data = filtered_df.groupby('sector').agg({
            'ticker': 'count',
            'pe_ratio': 'median',
            'roe': 'median',
            'dividend_yield': 'median',
            'market_cap': 'sum'
        }).round(2)
        sector_data.columns = ['Acciones', 'P/E Mediano', 'ROE Mediano', 'Div Yield Mediano', 'Market Cap Total']

        sector_data = sector_data.sort_values('Acciones', ascending=False)

        st.dataframe(sector_data, use_container_width=True)

        # Gráfico de Market Cap por sector
        fig = px.bar(
            sector_data.reset_index(),
            x='sector',
            y='Market Cap Total',
            title='Capitalización de Mercado por Sector',
            labels={'sector': 'Sector', 'Market Cap Total': 'Market Cap ($)'},
            color='Market Cap Total',
            color_continuous_scale='Viridis'
        )
        fig.update_layout(showlegend=False, height=400)
        fig.update_xaxis(tickangle=45)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Scatter Plot: P/E vs ROE
    st.subheader("🔍 Análisis Multivariable: P/E vs ROE")

    scatter_df = filtered_df[(filtered_df['pe_ratio'].notna()) &
                            (filtered_df['roe'].notna()) &
                            (filtered_df['pe_ratio'] > 0) &
                            (filtered_df['pe_ratio'] < 100) &
                            (filtered_df['roe'] > -0.5) &
                            (filtered_df['roe'] < 1.0)]

    if len(scatter_df) > 0:
        fig = px.scatter(
            scatter_df,
            x='pe_ratio',
            y='roe',
            color='sector',
            size='market_cap',
            hover_data=['ticker', 'name'],
            labels={'pe_ratio': 'P/E Ratio', 'roe': 'ROE'},
            title='Relación P/E vs ROE (tamaño = market cap)'
        )
        fig.update_layout(height=500)
        fig.update_yaxes(tickformat='.0%')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No hay suficientes datos para el gráfico scatter")

    # Tabla completa filtrada
    st.markdown("---")
    st.subheader("📋 Tabla Completa de Acciones")

    display_df = filtered_df[['ticker', 'name', 'sector', 'market', 'pe_ratio', 'pb_ratio',
                               'roe', 'dividend_yield']].copy()
    display_df.columns = ['Ticker', 'Nombre', 'Sector', 'Mercado', 'P/E', 'P/B', 'ROE', 'Div Yield']

    st.dataframe(
        display_df.head(50),
        use_container_width=True,
        hide_index=True
    )

    # Exportar datos
    if st.button("📥 Exportar a CSV", use_container_width=False):
        csv = filtered_df.to_csv(index=False)
        st.download_button(
            label="Descargar CSV",
            data=csv,
            file_name=f"market_overview_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )

else:
    st.error("No hay datos disponibles. Por favor ejecuta primero data_collector.py")
