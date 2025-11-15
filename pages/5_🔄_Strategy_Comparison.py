"""
Strategy Comparison - Compara el rendimiento de diferentes estrategias
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

from screener import StockScreener
from portfolio_builder import PortfolioBuilder
from config import WEIGHTING_STRATEGY

st.set_page_config(page_title="Strategy Comparison", page_icon="🔄", layout="wide")

st.title("🔄 Comparación de Estrategias")
st.markdown("### Compara el rendimiento histórico de diferentes estrategias de inversión")
st.markdown("---")

# Configuración en sidebar
st.sidebar.header("⚙️ Configuración")

initial_capital = st.sidebar.number_input(
    "Capital Inicial ($)",
    min_value=1000,
    max_value=10000000,
    value=100000,
    step=10000
)

top_n_stocks = st.sidebar.slider(
    "Número de Acciones por Estrategia",
    min_value=5,
    max_value=20,
    value=10
)

weighting_strategy = st.sidebar.selectbox(
    "Estrategia de Ponderación",
    ["equal", "market_cap", "risk_parity"],
    format_func=lambda x: {
        "equal": "Equal Weight",
        "market_cap": "Market Cap",
        "risk_parity": "Risk Parity"
    }[x]
)

st.sidebar.markdown("---")
run_comparison = st.sidebar.button("🚀 EJECUTAR COMPARACIÓN", use_container_width=True, type="primary")

# Función para ejecutar estrategia
def run_strategy(strategy_name, screener, builder, top_n, weighting, capital):
    """Ejecuta una estrategia y retorna resultados"""
    try:
        # Obtener acciones según estrategia
        if strategy_name == "Value":
            stocks = screener.value_screen().head(top_n)
        elif strategy_name == "Momentum":
            stocks = screener.momentum_screen().head(top_n)
        elif strategy_name == "Quality":
            stocks = screener.quality_screen().head(top_n)
        elif strategy_name == "Combined":
            stocks = screener.combined_score(top_n=top_n)
        else:
            return None, None, None

        if stocks.empty:
            return None, None, None

        tickers = stocks['ticker'].tolist()

        # Construir portfolio
        weights = builder.build_portfolio(tickers, weighting_strategy=weighting)

        # Simular rendimiento
        results, metrics = builder.simulate_portfolio(tickers, weights, initial_capital=capital)

        return results, metrics, tickers

    except Exception as e:
        st.error(f"Error en estrategia {strategy_name}: {str(e)}")
        return None, None, None

# Ejecutar comparación
if run_comparison or 'comparison_results' not in st.session_state:
    with st.spinner("🔄 Ejecutando comparación de estrategias..."):
        screener = StockScreener()
        builder = PortfolioBuilder()

        strategies = ["Value", "Momentum", "Quality", "Combined"]
        all_results = {}
        all_metrics = {}
        all_tickers = {}

        for strategy in strategies:
            results, metrics, tickers = run_strategy(
                strategy, screener, builder, top_n_stocks, weighting_strategy, initial_capital
            )
            if results is not None:
                all_results[strategy] = results
                all_metrics[strategy] = metrics
                all_tickers[strategy] = tickers

        if all_results:
            st.session_state.comparison_results = all_results
            st.session_state.comparison_metrics = all_metrics
            st.session_state.comparison_tickers = all_tickers
            st.success("✅ Comparación completada!")

# Mostrar resultados
if 'comparison_results' in st.session_state:
    all_results = st.session_state.comparison_results
    all_metrics = st.session_state.comparison_metrics
    all_tickers = st.session_state.comparison_tickers

    # Métricas comparativas
    st.subheader("📊 Comparación de Métricas")

    # Crear DataFrame de métricas
    metrics_data = []
    for strategy, metrics in all_metrics.items():
        metrics_data.append({
            'Estrategia': strategy,
            'Retorno Total': metrics.total_return,
            'Retorno Anualizado': metrics.annualized_return,
            'Volatilidad': metrics.volatility,
            'Sharpe Ratio': metrics.sharpe_ratio,
            'Max Drawdown': metrics.max_drawdown,
            'Valor Final': metrics.final_value
        })

    metrics_df = pd.DataFrame(metrics_data)

    # Mostrar métricas en columnas
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        best_return = metrics_df.loc[metrics_df['Retorno Anualizado'].idxmax()]
        st.metric(
            "🏆 Mejor Retorno Anualizado",
            f"{best_return['Retorno Anualizado']:.2%}",
            delta=best_return['Estrategia']
        )

    with col2:
        best_sharpe = metrics_df.loc[metrics_df['Sharpe Ratio'].idxmax()]
        st.metric(
            "⚡ Mejor Sharpe Ratio",
            f"{best_sharpe['Sharpe Ratio']:.2f}",
            delta=best_sharpe['Estrategia']
        )

    with col3:
        lowest_vol = metrics_df.loc[metrics_df['Volatilidad'].idxmin()]
        st.metric(
            "📉 Menor Volatilidad",
            f"{lowest_vol['Volatilidad']:.2%}",
            delta=lowest_vol['Estrategia']
        )

    with col4:
        lowest_dd = metrics_df.loc[metrics_df['Max Drawdown'].idxmax()]  # Más cercano a 0
        st.metric(
            "💪 Menor Drawdown",
            f"{lowest_dd['Max Drawdown']:.2%}",
            delta=lowest_dd['Estrategia']
        )

    st.markdown("---")

    # Tabla comparativa
    st.subheader("📋 Tabla Comparativa de Rendimiento")

    display_metrics = metrics_df.copy()
    display_metrics['Retorno Total'] = display_metrics['Retorno Total'].apply(lambda x: f"{x:.2%}")
    display_metrics['Retorno Anualizado'] = display_metrics['Retorno Anualizado'].apply(lambda x: f"{x:.2%}")
    display_metrics['Volatilidad'] = display_metrics['Volatilidad'].apply(lambda x: f"{x:.2%}")
    display_metrics['Sharpe Ratio'] = display_metrics['Sharpe Ratio'].apply(lambda x: f"{x:.2f}")
    display_metrics['Max Drawdown'] = display_metrics['Max Drawdown'].apply(lambda x: f"{x:.2%}")
    display_metrics['Valor Final'] = display_metrics['Valor Final'].apply(lambda x: f"${x:,.0f}")

    st.dataframe(display_metrics, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Gráfico de evolución
    st.subheader("📈 Evolución de los Portfolios")

    fig = go.Figure()

    colors = {
        'Value': '#667eea',
        'Momentum': '#764ba2',
        'Quality': '#f093fb',
        'Combined': '#4facfe'
    }

    for strategy, results in all_results.items():
        fig.add_trace(go.Scatter(
            x=results.index,
            y=results['value'],
            name=strategy,
            mode='lines',
            line=dict(color=colors.get(strategy, '#000000'), width=2)
        ))

    fig.add_hline(
        y=initial_capital,
        line_dash="dash",
        line_color="gray",
        annotation_text="Capital Inicial"
    )

    fig.update_layout(
        xaxis_title="Fecha",
        yaxis_title="Valor del Portfolio ($)",
        hovermode='x unified',
        height=500,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01
        )
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Gráficos comparativos
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📊 Retorno vs Riesgo")

        scatter_df = pd.DataFrame({
            'Estrategia': list(all_metrics.keys()),
            'Retorno Anualizado': [m.annualized_return for m in all_metrics.values()],
            'Volatilidad': [m.volatility for m in all_metrics.values()],
            'Sharpe Ratio': [m.sharpe_ratio for m in all_metrics.values()]
        })

        fig = px.scatter(
            scatter_df,
            x='Volatilidad',
            y='Retorno Anualizado',
            size='Sharpe Ratio',
            color='Estrategia',
            text='Estrategia',
            color_discrete_map=colors,
            labels={
                'Volatilidad': 'Volatilidad (Riesgo)',
                'Retorno Anualizado': 'Retorno Anualizado'
            }
        )

        fig.update_traces(textposition='top center')
        fig.update_layout(height=400)
        fig.update_xaxes(tickformat='.0%')
        fig.update_yaxes(tickformat='.0%')

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("⚡ Comparación de Sharpe Ratio")

        sharpe_df = pd.DataFrame({
            'Estrategia': list(all_metrics.keys()),
            'Sharpe Ratio': [m.sharpe_ratio for m in all_metrics.values()]
        }).sort_values('Sharpe Ratio', ascending=True)

        fig = px.bar(
            sharpe_df,
            y='Estrategia',
            x='Sharpe Ratio',
            orientation='h',
            color='Sharpe Ratio',
            color_continuous_scale='Viridis',
            text='Sharpe Ratio'
        )

        fig.update_traces(texttemplate='%{text:.2f}', textposition='outside')
        fig.update_layout(height=400, showlegend=False)

        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Drawdown comparison
    st.subheader("📉 Comparación de Drawdowns")

    fig = go.Figure()

    for strategy, results in all_results.items():
        cummax = results['value'].cummax()
        drawdown = (results['value'] - cummax) / cummax * 100

        fig.add_trace(go.Scatter(
            x=drawdown.index,
            y=drawdown,
            name=strategy,
            mode='lines',
            line=dict(color=colors.get(strategy, '#000000'), width=1.5)
        ))

    fig.update_layout(
        xaxis_title="Fecha",
        yaxis_title="Drawdown (%)",
        hovermode='x unified',
        height=400,
        legend=dict(
            yanchor="bottom",
            y=0.01,
            xanchor="right",
            x=0.99
        )
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Composición de estrategias
    st.subheader("🎯 Composición de cada Estrategia")

    tabs = st.tabs(["💎 Value", "🚀 Momentum", "⭐ Quality", "🎯 Combined"])

    for idx, (strategy, tab) in enumerate(zip(["Value", "Momentum", "Quality", "Combined"], tabs)):
        with tab:
            if strategy in all_tickers:
                tickers = all_tickers[strategy]
                metrics = all_metrics[strategy]

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Acciones", len(tickers))

                with col2:
                    st.metric("Retorno Anualizado", f"{metrics.annualized_return:.2%}")

                with col3:
                    st.metric("Sharpe Ratio", f"{metrics.sharpe_ratio:.2f}")

                st.markdown(f"**Acciones seleccionadas:** {', '.join(tickers)}")

    # Exportar resultados
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        csv = display_metrics.to_csv(index=False)
        st.download_button(
            label="📥 Descargar Comparación (CSV)",
            data=csv,
            file_name=f"strategy_comparison_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col2:
        # Exportar evolución combinada
        combined_evolution = pd.DataFrame({
            strategy: results['value'] for strategy, results in all_results.items()
        })
        evolution_csv = combined_evolution.to_csv()
        st.download_button(
            label="📥 Descargar Evolución (CSV)",
            data=evolution_csv,
            file_name=f"portfolio_evolution_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )

else:
    # Pantalla inicial
    st.info("👈 Configura los parámetros en la barra lateral y presiona 'EJECUTAR COMPARACIÓN'")

    st.markdown("""
    ## 🎯 ¿Qué hace esta herramienta?

    Esta página compara el rendimiento histórico de **4 estrategias de inversión** diferentes:

    ### 💎 Value Strategy
    - Busca acciones **infravaloradas**
    - Criterios: P/E bajo, P/B bajo, ROE alto, buen dividend yield
    - Ideal para inversores que buscan valor a largo plazo

    ### 🚀 Momentum Strategy
    - Selecciona acciones con **tendencia alcista**
    - Criterios: Retornos positivos 3M/6M, cerca de máximos
    - Para aprovechar tendencias del mercado

    ### ⭐ Quality Strategy
    - Enfocada en empresas de **alta calidad**
    - Criterios: ROE alto, deuda controlada, crecimiento de ingresos
    - Para inversores conservadores que buscan solidez

    ### 🎯 Combined Score
    - Combina las **3 estrategias anteriores**
    - Ponderación: 35% Value, 35% Momentum, 30% Quality
    - Enfoque balanceado y diversificado

    ---

    ## 📊 Métricas Comparadas

    - **Retorno Total y Anualizado**: Cuánto ganó cada estrategia
    - **Volatilidad**: Qué tan arriesgada es cada estrategia
    - **Sharpe Ratio**: Retorno ajustado por riesgo (mayor es mejor)
    - **Max Drawdown**: La peor caída desde un máximo

    ---

    ### 💡 Tip
    No existe una estrategia "perfecta". Cada una tiene ventajas según las condiciones del mercado.
    Lo importante es entender tu **perfil de riesgo** y **horizonte de inversión**.
    """)
