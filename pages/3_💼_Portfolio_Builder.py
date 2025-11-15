"""
Portfolio Builder - Construye y analiza portfolios personalizados
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

from portfolio_builder import PortfolioBuilder
from config import ALL_TICKERS, WEIGHTING_STRATEGY

st.set_page_config(page_title="Portfolio Builder", page_icon="💼", layout="wide")

st.title("💼 Portfolio Builder")
st.markdown("### Construye y analiza tu portfolio de inversión")
st.markdown("---")

# Inicializar builder
builder = PortfolioBuilder()

# Sidebar - Selección de acciones
st.sidebar.header("📝 Selección de Acciones")

# Opciones para seleccionar acciones
selection_method = st.sidebar.radio(
    "Método de Selección",
    ["Manual", "Desde Screener", "Top Combined Score"]
)

selected_tickers = []

if selection_method == "Manual":
    selected_tickers = st.sidebar.multiselect(
        "Selecciona Acciones",
        options=ALL_TICKERS,
        default=['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA'] if len(ALL_TICKERS) > 5 else ALL_TICKERS[:3]
    )

elif selection_method == "Desde Screener":
    if 'selected_tickers' in st.session_state:
        selected_tickers = st.session_state.selected_tickers
        st.sidebar.success(f"✅ {len(selected_tickers)} acciones del screener")
        if st.sidebar.button("Ver acciones seleccionadas"):
            st.sidebar.write(selected_tickers)
    else:
        st.sidebar.warning("No hay acciones del screener. Ve al Stock Screener primero.")

elif selection_method == "Top Combined Score":
    from screener import StockScreener
    top_n = st.sidebar.slider("Número de acciones", 5, 20, 10)
    if st.sidebar.button("Cargar Top Acciones"):
        screener = StockScreener()
        top_stocks = screener.combined_score(top_n=top_n)
        selected_tickers = top_stocks['ticker'].tolist()
        st.sidebar.success(f"✅ {len(selected_tickers)} acciones cargadas")

st.sidebar.markdown("---")

# Configuración del portfolio
st.sidebar.header("⚙️ Configuración")
weighting_strategy = st.sidebar.selectbox(
    "Estrategia de Ponderación",
    ["equal", "market_cap", "risk_parity"],
    format_func=lambda x: {
        "equal": "Equal Weight (Igual peso)",
        "market_cap": "Market Cap (Capitalización)",
        "risk_parity": "Risk Parity (Paridad de riesgo)"
    }[x]
)

initial_capital = st.sidebar.number_input(
    "Capital Inicial ($)",
    min_value=1000,
    max_value=10000000,
    value=100000,
    step=10000
)

build_portfolio = st.sidebar.button("🚀 CONSTRUIR PORTFOLIO", use_container_width=True, type="primary")

# Contenido principal
if selected_tickers and build_portfolio:
    with st.spinner("🔄 Construyendo portfolio..."):
        try:
            # Construir portfolio
            weights = builder.build_portfolio(selected_tickers, weighting_strategy=weighting_strategy)

            # Obtener información de stocks
            stock_info = builder._get_stock_info(selected_tickers)

            # Verificar diversificación
            is_valid, violations = builder.check_diversification(selected_tickers, weights)

            # Simular rendimiento
            results, metrics = builder.simulate_portfolio(
                selected_tickers,
                weights,
                initial_capital=initial_capital
            )

            # Guardar en session state
            st.session_state.portfolio_weights = weights
            st.session_state.portfolio_results = results
            st.session_state.portfolio_metrics = metrics
            st.session_state.stock_info = stock_info
            st.session_state.violations = violations

        except Exception as e:
            st.error(f"Error construyendo portfolio: {str(e)}")
            st.stop()

# Mostrar resultados
if 'portfolio_weights' in st.session_state:
    weights = st.session_state.portfolio_weights
    results = st.session_state.portfolio_results
    metrics = st.session_state.portfolio_metrics
    stock_info = st.session_state.stock_info
    violations = st.session_state.violations

    # Métricas principales
    st.subheader("📊 Métricas del Portfolio")
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("💰 Valor Final", f"${metrics.final_value:,.0f}",
                 delta=f"{metrics.total_return:.2%}")

    with col2:
        st.metric("📈 Retorno Anualizado", f"{metrics.annualized_return:.2%}")

    with col3:
        st.metric("📉 Volatilidad", f"{metrics.volatility:.2%}")

    with col4:
        st.metric("⚡ Sharpe Ratio", f"{metrics.sharpe_ratio:.2f}")

    with col5:
        st.metric("📊 Max Drawdown", f"{metrics.max_drawdown:.2%}")

    st.markdown("---")

    # Advertencias de diversificación
    if violations:
        with st.expander("⚠️ Advertencias de Diversificación", expanded=True):
            for violation in violations:
                st.warning(violation)

    # Gráficos
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("📈 Evolución del Portfolio")
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=results.index,
            y=results['value'],
            mode='lines',
            name='Valor del Portfolio',
            line=dict(color='#667eea', width=2),
            fill='tozeroy',
            fillcolor='rgba(102, 126, 234, 0.1)'
        ))

        fig.add_hline(
            y=initial_capital,
            line_dash="dash",
            line_color="red",
            annotation_text="Capital Inicial"
        )

        fig.update_layout(
            xaxis_title="Fecha",
            yaxis_title="Valor ($)",
            hovermode='x unified',
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🥧 Distribución de Pesos")
        weights_df = pd.DataFrame(list(weights.items()), columns=['Ticker', 'Peso'])
        weights_df = weights_df.sort_values('Peso', ascending=False)

        fig = px.pie(
            weights_df,
            values='Peso',
            names='Ticker',
            hole=0.4
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Drawdown
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📉 Drawdown del Portfolio")
        cummax = results['value'].cummax()
        drawdown = (results['value'] - cummax) / cummax * 100

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=drawdown.index,
            y=drawdown,
            fill='tozeroy',
            fillcolor='rgba(255, 0, 0, 0.2)',
            line=dict(color='darkred', width=2),
            name='Drawdown'
        ))

        fig.add_hline(
            y=metrics.max_drawdown * 100,
            line_dash="dash",
            line_color="black",
            annotation_text=f"Max DD: {metrics.max_drawdown:.2%}"
        )

        fig.update_layout(
            xaxis_title="Fecha",
            yaxis_title="Drawdown (%)",
            hovermode='x unified',
            height=300
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🎯 Diversificación por Sector")
        # Calcular pesos por sector
        sector_weights = {}
        for ticker, weight in weights.items():
            stock = stock_info[stock_info['ticker'] == ticker]
            if not stock.empty:
                sector = stock.iloc[0]['sector']
                sector_weights[sector] = sector_weights.get(sector, 0) + weight

        sector_df = pd.DataFrame(list(sector_weights.items()), columns=['Sector', 'Peso'])
        sector_df = sector_df.sort_values('Peso', ascending=False)

        fig = px.bar(
            sector_df,
            x='Peso',
            y='Sector',
            orientation='h',
            color='Peso',
            color_continuous_scale='Viridis'
        )
        fig.update_layout(showlegend=False, height=300)
        fig.update_xaxis(tickformat='.0%')
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Tabla de composición
    st.subheader("📋 Composición del Portfolio")
    composition_df = pd.DataFrame(list(weights.items()), columns=['Ticker', 'Peso'])

    # Agregar información adicional
    composition_df = composition_df.merge(stock_info[['ticker', 'name', 'sector', 'market']], left_on='Ticker', right_on='ticker', how='left')
    composition_df = composition_df.drop('ticker', axis=1)
    composition_df['Capital Asignado'] = composition_df['Peso'] * initial_capital
    composition_df = composition_df.sort_values('Peso', ascending=False)

    # Formatear
    composition_df['Peso'] = composition_df['Peso'].apply(lambda x: f"{x:.2%}")
    composition_df['Capital Asignado'] = composition_df['Capital Asignado'].apply(lambda x: f"${x:,.2f}")

    composition_df.columns = ['Ticker', 'Peso', 'Nombre', 'Sector', 'Mercado', 'Capital']

    st.dataframe(composition_df, use_container_width=True, hide_index=True)

    # Exportar
    col1, col2 = st.columns(2)

    with col1:
        csv = composition_df.to_csv(index=False)
        st.download_button(
            label="📥 Descargar Composición (CSV)",
            data=csv,
            file_name=f"portfolio_composition_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col2:
        results_csv = results.to_csv()
        st.download_button(
            label="📥 Descargar Histórico (CSV)",
            data=results_csv,
            file_name=f"portfolio_performance_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )

else:
    # Pantalla inicial
    st.info("👈 Selecciona acciones en la barra lateral y presiona 'CONSTRUIR PORTFOLIO'")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        ### ⚖️ Equal Weight
        - Peso igual para todas las acciones
        - Simple y efectivo
        - Reduce concentración
        """)

    with col2:
        st.markdown("""
        ### 📊 Market Cap
        - Peso por capitalización
        - Favorece grandes empresas
        - Similar a índices
        """)

    with col3:
        st.markdown("""
        ### ⚡ Risk Parity
        - Basado en volatilidad
        - Balancea riesgo
        - Más sofisticado
        """)
