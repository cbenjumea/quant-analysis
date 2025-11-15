"""
Stock Screener - Filtra acciones con criterios personalizados
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

from screener import StockScreener
from config import VALUE_PARAMS, MOMENTUM_PARAMS, QUALITY_PARAMS

st.set_page_config(page_title="Stock Screener", page_icon="🔍", layout="wide")

st.title("🔍 Stock Screener Interactivo")
st.markdown("### Filtra y descubre las mejores oportunidades de inversión")
st.markdown("---")

# Inicializar screener
screener = StockScreener()

# Sidebar con filtros
st.sidebar.header("⚙️ Configuración de Filtros")

# Selector de estrategia
strategy = st.sidebar.radio(
    "Selecciona una Estrategia",
    ["🎯 Combined Score", "💎 Value", "🚀 Momentum", "⭐ Quality", "🔧 Custom"],
    index=0
)

st.sidebar.markdown("---")

# Configuración personalizada según estrategia
if strategy == "💎 Value" or strategy == "🔧 Custom":
    st.sidebar.subheader("💎 Parámetros Value")
    max_pe = st.sidebar.slider(
        "P/E Ratio Máximo",
        min_value=5.0,
        max_value=30.0,
        value=float(VALUE_PARAMS['max_pe_ratio']),
        step=0.5
    )
    max_pb = st.sidebar.slider(
        "P/B Ratio Máximo",
        min_value=0.5,
        max_value=5.0,
        value=float(VALUE_PARAMS['max_pb_ratio']),
        step=0.1
    )
    min_roe = st.sidebar.slider(
        "ROE Mínimo",
        min_value=0.0,
        max_value=0.50,
        value=float(VALUE_PARAMS['min_roe']),
        step=0.01,
        format="%.2f"
    )
    min_div = st.sidebar.slider(
        "Dividend Yield Mínimo",
        min_value=0.0,
        max_value=0.10,
        value=float(VALUE_PARAMS['min_dividend_yield']),
        step=0.005,
        format="%.3f"
    )

if strategy == "🚀 Momentum" or strategy == "🔧 Custom":
    st.sidebar.subheader("🚀 Parámetros Momentum")
    min_return_6m = st.sidebar.slider(
        "Retorno 6M Mínimo",
        min_value=0.0,
        max_value=0.50,
        value=float(MOMENTUM_PARAMS['min_return_6m']),
        step=0.05,
        format="%.2f"
    )
    min_return_3m = st.sidebar.slider(
        "Retorno 3M Mínimo",
        min_value=0.0,
        max_value=0.30,
        value=float(MOMENTUM_PARAMS['min_return_3m']),
        step=0.05,
        format="%.2f"
    )

if strategy == "⭐ Quality" or strategy == "🔧 Custom":
    st.sidebar.subheader("⭐ Parámetros Quality")
    min_roe_quality = st.sidebar.slider(
        "ROE Mínimo (Quality)",
        min_value=0.0,
        max_value=0.50,
        value=float(QUALITY_PARAMS['min_roe']),
        step=0.01,
        format="%.2f"
    )
    max_debt = st.sidebar.slider(
        "Debt/Equity Máximo",
        min_value=0.0,
        max_value=2.0,
        value=float(QUALITY_PARAMS['max_debt_to_equity']),
        step=0.1
    )
    min_revenue_growth = st.sidebar.slider(
        "Revenue Growth Mínimo",
        min_value=0.0,
        max_value=0.50,
        value=float(QUALITY_PARAMS['min_revenue_growth']),
        step=0.05,
        format="%.2f"
    )

# Número de resultados
top_n = st.sidebar.slider("Número de Resultados", min_value=5, max_value=50, value=20, step=5)

st.sidebar.markdown("---")
run_screening = st.sidebar.button("🔍 EJECUTAR SCREENING", use_container_width=True, type="primary")

# Contenido principal
if run_screening or 'screening_results' not in st.session_state:
    with st.spinner("🔄 Ejecutando screening..."):
        try:
            if strategy == "🎯 Combined Score":
                results = screener.combined_score(top_n=top_n)
                score_col = 'combined_score'
                title = "Combined Score"

            elif strategy == "💎 Value":
                results = screener.value_screen()
                results = results.head(top_n)
                score_col = 'value_score'
                title = "Value Screen"

            elif strategy == "🚀 Momentum":
                results = screener.momentum_screen()
                results = results.head(top_n)
                score_col = 'momentum_score'
                title = "Momentum Screen"

            elif strategy == "⭐ Quality":
                results = screener.quality_screen()
                results = results.head(top_n)
                score_col = 'quality_score'
                title = "Quality Screen"

            else:  # Custom
                # Ejecutar combined score y filtrar manualmente
                results = screener.combined_score(top_n=100)
                score_col = 'combined_score'
                title = "Custom Filter"

            st.session_state.screening_results = results
            st.session_state.score_col = score_col
            st.session_state.title = title

        except Exception as e:
            st.error(f"Error en screening: {str(e)}")
            st.stop()

# Mostrar resultados
if 'screening_results' in st.session_state:
    results = st.session_state.screening_results
    score_col = st.session_state.score_col
    title = st.session_state.title

    if not results.empty:
        # Métricas principales
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("📊 Acciones Encontradas", len(results))

        with col2:
            avg_score = results[score_col].mean()
            st.metric("📈 Score Promedio", f"{avg_score:.4f}")

        with col3:
            us_count = len(results[results['market'] == 'US'])
            st.metric("🇺🇸 USA", us_count)

        with col4:
            eu_count = len(results[results['market'] == 'Europe'])
            st.metric("🇪🇺 Europa", eu_count)

        st.markdown("---")

        # Gráfico de scores
        col1, col2 = st.columns([2, 1])

        with col1:
            st.subheader(f"📊 Top {len(results)} - {title}")
            fig = px.bar(
                results.head(20),
                x='ticker',
                y=score_col,
                color=score_col,
                color_continuous_scale='Viridis',
                labels={'ticker': 'Ticker', score_col: 'Score'},
                hover_data=['name', 'sector']
            )
            fig.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("🌍 Por Mercado")
            market_counts = results['market'].value_counts()
            fig = px.pie(
                values=market_counts.values,
                names=market_counts.index,
                color_discrete_sequence=['#667eea', '#764ba2']
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")

        # Distribución por sector
        st.subheader("🎯 Distribución por Sector")
        sector_counts = results['sector'].value_counts().head(10)

        fig = px.bar(
            x=sector_counts.values,
            y=sector_counts.index,
            orientation='h',
            labels={'x': 'Número de Acciones', 'y': 'Sector'},
            color=sector_counts.values,
            color_continuous_scale='Blues'
        )
        fig.update_layout(showlegend=False, height=350)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")

        # Tabla detallada
        st.subheader("📋 Resultados Detallados")

        # Preparar columnas para mostrar
        if score_col == 'combined_score':
            display_cols = ['ticker', 'name', 'sector', 'market', 'value_score',
                           'momentum_score', 'quality_score', 'combined_score']
            col_names = ['Ticker', 'Nombre', 'Sector', 'Mercado', 'Value',
                        'Momentum', 'Quality', 'Combined']
        else:
            display_cols = ['ticker', 'name', 'sector', 'market', score_col]
            col_names = ['Ticker', 'Nombre', 'Sector', 'Mercado', 'Score']

        display_df = results[display_cols].copy()
        display_df.columns = col_names

        # Formatear scores
        for col in col_names:
            if 'Score' in col or col in ['Value', 'Momentum', 'Quality', 'Combined']:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.4f}" if pd.notna(x) else "N/A")

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=400
        )

        # Botones de acción
        col1, col2 = st.columns(2)

        with col1:
            csv = results.to_csv(index=False)
            st.download_button(
                label="📥 Descargar Resultados (CSV)",
                data=csv,
                file_name=f"screening_{title.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True
            )

        with col2:
            if st.button("💼 Crear Portfolio con estas acciones", use_container_width=True):
                st.session_state.selected_tickers = results['ticker'].tolist()
                st.success(f"✅ {len(results)} acciones seleccionadas para portfolio")
                st.info("Ve a la página 'Portfolio Builder' para continuar")

    else:
        st.warning("⚠️ No se encontraron acciones que cumplan los criterios")
        st.info("Intenta ajustar los filtros en la barra lateral")

else:
    # Pantalla inicial
    st.info("👈 Configura los filtros en la barra lateral y presiona 'EJECUTAR SCREENING'")

    # Mostrar información sobre las estrategias
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        ### 💎 Value Strategy
        Busca acciones **infravaloradas**:
        - P/E Ratio bajo
        - P/B Ratio bajo
        - ROE alto
        - Dividend yield atractivo

        ### 🚀 Momentum Strategy
        Busca acciones con **tendencia alcista**:
        - Retornos positivos recientes
        - Cerca de máximos de 52 semanas
        - Fuerte momentum
        """)

    with col2:
        st.markdown("""
        ### ⭐ Quality Strategy
        Busca empresas de **alta calidad**:
        - ROE alto
        - Deuda controlada
        - Crecimiento de ingresos
        - Ratios saludables

        ### 🎯 Combined Score
        Combina las **3 estrategias**:
        - 35% Value
        - 35% Momentum
        - 30% Quality
        """)
