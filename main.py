"""
Script principal para ejecutar el pipeline completo de análisis cuantitativo.

Este script ejecuta:
1. Recolección de datos (opcional)
2. Screening de acciones
3. Construcción de portfolio
4. Generación de reportes
"""

import logging
import argparse
from datetime import datetime
from pathlib import Path

from data_collector import DataCollector
from screener import StockScreener
from portfolio_builder import PortfolioBuilder
from config import DATA_DIR, TOP_N_STOCKS

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def collect_data(update_only: bool = False) -> None:
    """
    Recolectar datos de mercado.

    Args:
        update_only: Si True, solo actualiza datos recientes. Si False, descarga todo.
    """
    logger.info("=" * 80)
    logger.info("PASO 1: RECOLECCIÓN DE DATOS")
    logger.info("=" * 80)

    collector = DataCollector()

    try:
        if update_only:
            logger.info("Actualizando datos existentes...")
            collector.update_data()
        else:
            logger.info("Descargando datos históricos completos...")
            collector.download_historical_data()
            collector.download_fundamentals()

        logger.info("✓ Recolección de datos completada")

    except Exception as e:
        logger.error(f"✗ Error en recolección de datos: {str(e)}")
        raise
    finally:
        collector.close()


def run_screening(top_n: int = TOP_N_STOCKS) -> dict:
    """
    Ejecutar estrategias de screening.

    Args:
        top_n: Número de acciones top a seleccionar

    Returns:
        Diccionario con resultados de cada estrategia
    """
    logger.info("\n" + "=" * 80)
    logger.info("PASO 2: SCREENING DE ACCIONES")
    logger.info("=" * 80)

    screener = StockScreener()

    try:
        # Ejecutar todas las estrategias
        results = screener.get_screen_summary()

        # Mostrar resumen
        logger.info(f"\nResultados del Screening:")
        logger.info(f"  Value Screen:    {len(results['value'])} acciones")
        logger.info(f"  Momentum Screen: {len(results['momentum'])} acciones")
        logger.info(f"  Quality Screen:  {len(results['quality'])} acciones")
        logger.info(f"  Combined Top {top_n}:  {len(results['combined'])} acciones")

        # Mostrar top 5 del combined score
        if not results['combined'].empty:
            logger.info(f"\nTop 5 Acciones (Combined Score):")
            for idx, row in results['combined'].head(5).iterrows():
                logger.info(f"  {idx + 1}. {row['ticker']:6s} - {row['name']:40s} - Score: {row['combined_score']:.4f}")

        logger.info("✓ Screening completado")
        return results

    except Exception as e:
        logger.error(f"✗ Error en screening: {str(e)}")
        raise


def build_and_simulate_portfolio(tickers: list, top_n: int = 10) -> None:
    """
    Construir y simular portfolio.

    Args:
        tickers: Lista de tickers a incluir
        top_n: Número de acciones a incluir en el portfolio
    """
    logger.info("\n" + "=" * 80)
    logger.info("PASO 3: CONSTRUCCIÓN Y SIMULACIÓN DE PORTFOLIO")
    logger.info("=" * 80)

    builder = PortfolioBuilder()

    try:
        # Seleccionar top N
        portfolio_tickers = tickers[:top_n]
        logger.info(f"\nConstruyendo portfolio con {len(portfolio_tickers)} acciones:")
        logger.info(f"  Tickers: {', '.join(portfolio_tickers)}")

        # Calcular pesos
        weights = builder.build_portfolio(portfolio_tickers, enforce_limits=True)

        logger.info(f"\nPesos del Portfolio:")
        for ticker, weight in sorted(weights.items(), key=lambda x: x[1], reverse=True):
            logger.info(f"  {ticker}: {weight:>6.2%}")

        # Verificar diversificación
        is_valid, violations = builder.check_diversification(portfolio_tickers, weights)
        if not is_valid:
            logger.warning(f"\n⚠ Advertencias de diversificación:")
            for violation in violations:
                logger.warning(f"  - {violation}")

        # Simular rendimiento
        logger.info(f"\nSimulando rendimiento del portfolio...")
        results, metrics = builder.simulate_portfolio(portfolio_tickers, weights)

        # Mostrar métricas
        logger.info(f"\nMétricas del Portfolio:")
        logger.info(f"  Retorno Total:        {metrics.total_return:>10.2%}")
        logger.info(f"  Retorno Anualizado:   {metrics.annualized_return:>10.2%}")
        logger.info(f"  Volatilidad Anual:    {metrics.volatility:>10.2%}")
        logger.info(f"  Sharpe Ratio:         {metrics.sharpe_ratio:>10.2f}")
        logger.info(f"  Max Drawdown:         {metrics.max_drawdown:>10.2%}")
        logger.info(f"  Días Ganadores:       {metrics.winning_days_pct:>10.2%}")
        logger.info(f"  Valor Final:          ${metrics.final_value:>10,.2f}")

        # Guardar resultados
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        portfolio_file = DATA_DIR / f"portfolio_results_{timestamp}.csv"
        results.to_csv(portfolio_file)
        logger.info(f"\n✓ Resultados guardados en: {portfolio_file}")

    except Exception as e:
        logger.error(f"✗ Error en construcción de portfolio: {str(e)}")
        raise


def main() -> None:
    """Función principal."""
    parser = argparse.ArgumentParser(
        description='Análisis Cuantitativo de Acciones USA y Europa'
    )

    parser.add_argument(
        '--skip-data',
        action='store_true',
        help='Omitir recolección de datos (usar datos existentes)'
    )

    parser.add_argument(
        '--update-only',
        action='store_true',
        help='Solo actualizar datos recientes (no descargar histórico completo)'
    )

    parser.add_argument(
        '--top-n',
        type=int,
        default=10,
        help='Número de acciones top para el portfolio (default: 10)'
    )

    parser.add_argument(
        '--screening-top',
        type=int,
        default=TOP_N_STOCKS,
        help=f'Número de acciones top en screening (default: {TOP_N_STOCKS})'
    )

    args = parser.parse_args()

    try:
        logger.info("\n")
        logger.info("╔" + "═" * 78 + "╗")
        logger.info("║" + " " * 15 + "ANÁLISIS CUANTITATIVO DE ACCIONES" + " " * 30 + "║")
        logger.info("║" + " " * 22 + "USA y Europa" + " " * 45 + "║")
        logger.info("╚" + "═" * 78 + "╝")
        logger.info("")

        # Paso 1: Recolección de datos
        if not args.skip_data:
            collect_data(update_only=args.update_only)
        else:
            logger.info("Omitiendo recolección de datos (usando datos existentes)")

        # Paso 2: Screening
        screening_results = run_screening(top_n=args.screening_top)

        # Paso 3: Portfolio
        if not screening_results['combined'].empty:
            top_tickers = screening_results['combined']['ticker'].tolist()
            build_and_simulate_portfolio(top_tickers, top_n=args.top_n)
        else:
            logger.warning("No hay suficientes acciones en el combined score para construir portfolio")

        # Finalización
        logger.info("\n" + "=" * 80)
        logger.info("✓ PIPELINE COMPLETADO EXITOSAMENTE")
        logger.info("=" * 80)
        logger.info("\nPasos siguientes:")
        logger.info("  1. Revisar los archivos CSV generados en /data/")
        logger.info("  2. Abrir notebooks/analysis.ipynb para análisis visual")
        logger.info("  3. Ejecutar 'pytest tests/' para verificar integridad")

    except Exception as e:
        logger.error(f"\n✗ ERROR FATAL: {str(e)}")
        logger.error("Pipeline abortado")
        raise


if __name__ == "__main__":
    main()
