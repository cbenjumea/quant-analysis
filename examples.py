"""
Ejemplos de uso del sistema de análisis cuantitativo.

Este archivo contiene ejemplos prácticos de cómo usar los diferentes módulos.
"""

import logging
from datetime import datetime, timedelta

from data_collector import DataCollector
from screener import StockScreener
from portfolio_builder import PortfolioBuilder
from config import SP500_TICKERS, EUROPEAN_TICKERS

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_1_basic_screening():
    """Ejemplo 1: Screening básico con todas las estrategias."""
    print("\n" + "=" * 80)
    print("EJEMPLO 1: SCREENING BÁSICO")
    print("=" * 80 + "\n")

    screener = StockScreener()

    # Value Screen
    print("1. Value Screen (acciones infravaloradas):")
    value_stocks = screener.value_screen()
    print(f"   Encontradas: {len(value_stocks)} acciones")
    if not value_stocks.empty:
        print("\n   Top 5:")
        for idx, row in value_stocks.head(5).iterrows():
            print(f"   - {row['ticker']:6s} | P/E: {row['pe_ratio']:6.2f} | ROE: {row['roe']:6.2%} | Div: {row['dividend_yield']:6.2%}")

    # Momentum Screen
    print("\n2. Momentum Screen (tendencia alcista):")
    momentum_stocks = screener.momentum_screen()
    print(f"   Encontradas: {len(momentum_stocks)} acciones")
    if not momentum_stocks.empty:
        print("\n   Top 5:")
        for idx, row in momentum_stocks.head(5).iterrows():
            print(f"   - {row['ticker']:6s} | 6M: {row['return_6m']:6.2%} | 3M: {row['return_3m']:6.2%}")

    # Quality Screen
    print("\n3. Quality Screen (alta calidad financiera):")
    quality_stocks = screener.quality_screen()
    print(f"   Encontradas: {len(quality_stocks)} acciones")
    if not quality_stocks.empty:
        print("\n   Top 5:")
        for idx, row in quality_stocks.head(5).iterrows():
            print(f"   - {row['ticker']:6s} | ROE: {row['roe']:6.2%} | D/E: {row['debt_to_equity']:6.2f}")

    # Combined Score
    print("\n4. Combined Score (ranking multi-factor):")
    combined = screener.combined_score(top_n=10)
    if not combined.empty:
        print(f"\n   Top 10 Acciones:")
        for idx, row in combined.iterrows():
            print(f"   {idx+1:2d}. {row['ticker']:6s} - {row['name']:40s} | Score: {row['combined_score']:.4f}")


def example_2_custom_value_screening():
    """Ejemplo 2: Value screening personalizado con filtros adicionales."""
    print("\n" + "=" * 80)
    print("EJEMPLO 2: VALUE SCREENING PERSONALIZADO")
    print("=" * 80 + "\n")

    screener = StockScreener()

    # Value screen estándar
    value_stocks = screener.value_screen()

    # Aplicar filtros personalizados
    custom_value = value_stocks[
        (value_stocks['pe_ratio'] < 12) &           # P/E muy bajo
        (value_stocks['pb_ratio'] < 1.5) &          # P/B atractivo
        (value_stocks['dividend_yield'] > 0.03) &   # Dividend yield > 3%
        (value_stocks['market_cap'] > 1e9)          # Market cap > $1B
    ].copy()

    print(f"Acciones encontradas con filtros estrictos: {len(custom_value)}")

    if not custom_value.empty:
        print("\nTop Value Stocks (criterios estrictos):")
        for idx, row in custom_value.head(10).iterrows():
            print(f"  {row['ticker']:6s} | {row['name']:40s}")
            print(f"          P/E: {row['pe_ratio']:6.2f} | P/B: {row['pb_ratio']:6.2f} | Div: {row['dividend_yield']:6.2%}")


def example_3_sector_analysis():
    """Ejemplo 3: Análisis por sectores."""
    print("\n" + "=" * 80)
    print("EJEMPLO 3: ANÁLISIS POR SECTORES")
    print("=" * 80 + "\n")

    screener = StockScreener()

    # Obtener todas las acciones con datos
    all_data = screener._get_stock_data()

    # Agrupar por sector
    sector_summary = all_data.groupby('sector').agg({
        'ticker': 'count',
        'pe_ratio': 'mean',
        'roe': 'mean',
        'debt_to_equity': 'mean',
        'market_cap': 'sum'
    }).round(2)

    sector_summary.columns = ['Num Stocks', 'Avg P/E', 'Avg ROE', 'Avg D/E', 'Total Market Cap']

    print("Resumen por Sector:")
    print(sector_summary.to_string())

    # Encontrar el mejor sector por ROE
    best_sector = sector_summary['Avg ROE'].idxmax()
    print(f"\nMejor sector por ROE promedio: {best_sector}")

    # Acciones del mejor sector
    best_sector_stocks = all_data[all_data['sector'] == best_sector].sort_values('roe', ascending=False)
    print(f"\nTop 5 acciones de {best_sector}:")
    for idx, row in best_sector_stocks.head(5).iterrows():
        print(f"  {row['ticker']:6s} - {row['name']:40s} | ROE: {row['roe']:6.2%}")


def example_4_portfolio_comparison():
    """Ejemplo 4: Comparar diferentes estrategias de ponderación."""
    print("\n" + "=" * 80)
    print("EJEMPLO 4: COMPARACIÓN DE ESTRATEGIAS DE PORTFOLIO")
    print("=" * 80 + "\n")

    # Seleccionar algunas acciones conocidas
    tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'JPM', 'JNJ', 'WMT']

    builder = PortfolioBuilder()

    strategies = ['equal', 'market_cap']

    for strategy in strategies:
        print(f"\n{strategy.upper()} WEIGHT:")
        print("-" * 60)

        weights = builder.calculate_weights(tickers, strategy=strategy)

        # Mostrar pesos
        print("Pesos:")
        for ticker in sorted(weights.keys(), key=lambda x: weights[x], reverse=True):
            print(f"  {ticker:6s}: {weights[ticker]:>6.2%}")

        # Simular rendimiento
        try:
            results, metrics = builder.simulate_portfolio(
                tickers,
                weights,
                initial_capital=100000
            )

            print(f"\nMétricas:")
            print(f"  Retorno Total:      {metrics.total_return:>8.2%}")
            print(f"  Retorno Anualizado: {metrics.annualized_return:>8.2%}")
            print(f"  Volatilidad:        {metrics.volatility:>8.2%}")
            print(f"  Sharpe Ratio:       {metrics.sharpe_ratio:>8.2f}")
            print(f"  Max Drawdown:       {metrics.max_drawdown:>8.2%}")

        except Exception as e:
            print(f"  Error en simulación: {str(e)}")


def example_5_us_vs_europe():
    """Ejemplo 5: Comparar acciones USA vs Europa."""
    print("\n" + "=" * 80)
    print("EJEMPLO 5: USA vs EUROPA")
    print("=" * 80 + "\n")

    screener = StockScreener()

    # Obtener todas las acciones
    all_data = screener._get_stock_data()

    # Separar por mercado
    us_stocks = all_data[all_data['market'] == 'US']
    eu_stocks = all_data[all_data['market'] == 'Europe']

    print("ESTADÍSTICAS COMPARATIVAS:\n")

    metrics = ['pe_ratio', 'pb_ratio', 'roe', 'debt_to_equity', 'dividend_yield']

    print(f"{'Métrica':20s} | {'USA':>10s} | {'Europa':>10s}")
    print("-" * 50)

    for metric in metrics:
        us_avg = us_stocks[metric].mean()
        eu_avg = eu_stocks[metric].mean()

        us_str = f"{us_avg:.2f}" if not pd.isna(us_avg) else "N/A"
        eu_str = f"{eu_avg:.2f}" if not pd.isna(eu_avg) else "N/A"

        print(f"{metric:20s} | {us_str:>10s} | {eu_str:>10s}")

    print(f"\nNúmero de acciones:")
    print(f"  USA:    {len(us_stocks)}")
    print(f"  Europa: {len(eu_stocks)}")


def example_6_momentum_backtest():
    """Ejemplo 6: Backtest de estrategia de momentum."""
    print("\n" + "=" * 80)
    print("EJEMPLO 6: BACKTEST DE MOMENTUM")
    print("=" * 80 + "\n")

    screener = StockScreener()
    builder = PortfolioBuilder()

    # Obtener acciones con momentum
    momentum_stocks = screener.momentum_screen()

    if momentum_stocks.empty:
        print("No hay acciones que cumplan los criterios de momentum")
        return

    # Top 10 por momentum score
    top_momentum = momentum_stocks.head(10)
    tickers = top_momentum['ticker'].tolist()

    print(f"Portfolio de Momentum - Top 10:")
    for idx, row in top_momentum.iterrows():
        print(f"  {row['ticker']:6s} - 6M: {row['return_6m']:>7.2%} | 3M: {row['return_3m']:>7.2%} | Score: {row['momentum_score']:.4f}")

    # Construir y simular portfolio
    weights = builder.build_portfolio(tickers, weighting_strategy='equal')

    print(f"\nSimulando rendimiento histórico...")

    try:
        results, metrics = builder.simulate_portfolio(
            tickers,
            weights,
            rebalance_freq=21  # Rebalanceo mensual
        )

        print(f"\nResultados del Backtest:")
        print(f"  Período:            {results.index[0].strftime('%Y-%m-%d')} a {results.index[-1].strftime('%Y-%m-%d')}")
        print(f"  Retorno Total:      {metrics.total_return:>8.2%}")
        print(f"  Retorno Anualizado: {metrics.annualized_return:>8.2%}")
        print(f"  Volatilidad:        {metrics.volatility:>8.2%}")
        print(f"  Sharpe Ratio:       {metrics.sharpe_ratio:>8.2f}")
        print(f"  Max Drawdown:       {metrics.max_drawdown:>8.2%}")
        print(f"  Días Ganadores:     {metrics.winning_days_pct:>8.2%}")
        print(f"  Valor Final:        ${metrics.final_value:>,.2f}")

    except Exception as e:
        print(f"Error en backtest: {str(e)}")


def example_7_update_specific_stocks():
    """Ejemplo 7: Actualizar datos de acciones específicas."""
    print("\n" + "=" * 80)
    print("EJEMPLO 7: ACTUALIZAR DATOS ESPECÍFICOS")
    print("=" * 80 + "\n")

    # Definir acciones de interés
    my_watchlist = ['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'TSLA']

    print(f"Actualizando datos para: {', '.join(my_watchlist)}\n")

    collector = DataCollector()

    try:
        # Actualizar solo estas acciones
        collector.update_data(
            tickers=my_watchlist,
            update_prices=True,
            update_fundamentals=True
        )

        print("\n✓ Actualización completada")

        # Mostrar información actualizada
        screener = StockScreener()
        data = screener._get_stock_data()
        watchlist_data = data[data['ticker'].isin(my_watchlist)]

        print("\nInformación actualizada:")
        for idx, row in watchlist_data.iterrows():
            print(f"\n{row['ticker']} - {row['name']}")
            print(f"  Sector: {row['sector']}")
            print(f"  P/E: {row['pe_ratio']:.2f}" if pd.notna(row['pe_ratio']) else "  P/E: N/A")
            print(f"  ROE: {row['roe']:.2%}" if pd.notna(row['roe']) else "  ROE: N/A")

    except Exception as e:
        print(f"Error: {str(e)}")
    finally:
        collector.close()


def main():
    """Ejecutar todos los ejemplos."""
    import pandas as pd
    pd.set_option('display.max_columns', None)

    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 25 + "EJEMPLOS DE USO" + " " * 38 + "║")
    print("╚" + "═" * 78 + "╝")

    examples = [
        ("Screening Básico", example_1_basic_screening),
        ("Value Screening Personalizado", example_2_custom_value_screening),
        ("Análisis por Sectores", example_3_sector_analysis),
        ("Comparación de Portfolios", example_4_portfolio_comparison),
        ("USA vs Europa", example_5_us_vs_europe),
        ("Backtest de Momentum", example_6_momentum_backtest),
        ("Actualizar Datos Específicos", example_7_update_specific_stocks),
    ]

    print("\nEjemplos disponibles:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"  {i}. {name}")

    print("\nEjecutar todos? (y/n): ", end="")
    choice = input().lower()

    if choice == 'y':
        for name, func in examples:
            try:
                func()
                input("\nPresiona Enter para continuar al siguiente ejemplo...")
            except Exception as e:
                print(f"\nError en ejemplo '{name}': {str(e)}")
                input("\nPresiona Enter para continuar...")
    else:
        print("\nPara ejecutar un ejemplo específico, modifica este archivo o llama a la función directamente.")


if __name__ == "__main__":
    # Importar pandas para los ejemplos
    import pandas as pd

    # Ejecutar ejemplos individuales descomentando la línea deseada:
    # example_1_basic_screening()
    # example_2_custom_value_screening()
    # example_3_sector_analysis()
    # example_4_portfolio_comparison()
    # example_5_us_vs_europe()
    # example_6_momentum_backtest()
    # example_7_update_specific_stocks()

    # O ejecutar el menú interactivo:
    main()
