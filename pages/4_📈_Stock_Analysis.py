"""
Stock Analysis - Análisis individual de acciones
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sqlite3

from config import DB_PATH, ALL_TICKERS
from data_collector import DataCollector

st.set_page_config(page_title="Stock Analysis", page_icon="📈", layout="wide")

st.title("📈 Análisis Individual de Acciones")
st.markdown("### Análisis detallado de acciones individuales")
st.markdown("---")

# Selector de acción
selected_ticker = st.selectbox(
    "Selecciona una Acción",
    options=ALL_TICKERS,
    index=0
)

if selected_ticker:
    collector = DataCollector()

    # Cargar datos de precios
    prices_df = collector.get_latest_prices(selected_ticker, days=365)

    # Cargar fundamentales
    fundamentals = collector.get_fundamentals(selected_ticker)

    # Información básica
    with sqlite3.connect(str(DB_PATH)) as conn:
        stock_info = pd.read_sql_query(
            f"SELECT * FROM stocks WHERE ticker = '{selected_ticker}'",
            conn
        )

    if not stock_info.empty:
        info = stock_info.iloc[0]

        # Header con información
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Ticker", selected_ticker)
            st.caption(info['name'])

        with col2:
            st.metric("Sector", info['sector'])

        with col3:
            st.metric("Mercado", info['market'])

        with col4:
            market_cap = info['market_cap']
            if pd.notna(market_cap):
                st.metric("Market Cap", f"${market_cap/1e9:.2f}B")

        st.markdown("---")

    # Gráfico de precios
    if not prices_df.empty:
        st.subheader("📊 Evolución del Precio")

        fig = go.Figure()

        fig.add_trace(go.Candlestick(
            x=prices_df['date'],
            open=prices_df['open'],
            high=prices_df['high'],
            low=prices_df['low'],
            close=prices_df['close'],
            name='Precio'
        ))

        # Agregar media móvil
        prices_df['MA_50'] = prices_df['close'].rolling(window=50).mean()
        prices_df['MA_200'] = prices_df['close'].rolling(window=200).mean()

        fig.add_trace(go.Scatter(
            x=prices_df['date'],
            y=prices_df['MA_50'],
            name='MA 50',
            line=dict(color='orange', width=1)
        ))

        fig.add_trace(go.Scatter(
            x=prices_df['date'],
            y=prices_df['MA_200'],
            name='MA 200',
            line=dict(color='red', width=1)
        ))

        fig.update_layout(
            xaxis_title="Fecha",
            yaxis_title="Precio ($)",
            hovermode='x unified',
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

    # Métricas fundamentales
    if fundamentals:
        st.markdown("---")
        st.subheader("📋 Métricas Fundamentales")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            pe = fundamentals.get('pe_ratio')
            st.metric("P/E Ratio", f"{pe:.2f}" if pd.notna(pe) else "N/A")

        with col2:
            pb = fundamentals.get('pb_ratio')
            st.metric("P/B Ratio", f"{pb:.2f}" if pd.notna(pb) else "N/A")

        with col3:
            roe = fundamentals.get('roe')
            st.metric("ROE", f"{roe:.2%}" if pd.notna(roe) else "N/A")

        with col4:
            div_yield = fundamentals.get('dividend_yield')
            st.metric("Div Yield", f"{div_yield:.2%}" if pd.notna(div_yield) else "N/A")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            de = fundamentals.get('debt_to_equity')
            st.metric("Debt/Equity", f"{de:.2f}" if pd.notna(de) else "N/A")

        with col2:
            cr = fundamentals.get('current_ratio')
            st.metric("Current Ratio", f"{cr:.2f}" if pd.notna(cr) else "N/A")

        with col3:
            rev_growth = fundamentals.get('revenue_growth')
            st.metric("Revenue Growth", f"{rev_growth:.2%}" if pd.notna(rev_growth) else "N/A")

        with col4:
            peg = fundamentals.get('peg_ratio')
            st.metric("PEG Ratio", f"{peg:.2f}" if pd.notna(peg) else "N/A")

    # Estadísticas de precio
    if not prices_df.empty:
        st.markdown("---")
        st.subheader("📊 Estadísticas de Precio")

        col1, col2, col3, col4 = st.columns(4)

        current_price = prices_df.iloc[-1]['close']
        max_52w = prices_df['high'].max()
        min_52w = prices_df['low'].min()

        with col1:
            st.metric("Precio Actual", f"${current_price:.2f}")

        with col2:
            st.metric("Máximo 52 semanas", f"${max_52w:.2f}")

        with col3:
            st.metric("Mínimo 52 semanas", f"${min_52w:.2f}")

        with col4:
            distance_from_high = (max_52w - current_price) / max_52w
            st.metric("% del máximo", f"{(1-distance_from_high):.2%}")

    collector.close()

else:
    st.info("Selecciona una acción para ver el análisis")
