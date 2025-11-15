"""
Script para validar que el entorno está correctamente configurado.

Ejecuta este script después de la instalación para verificar que todo funciona.
"""

import sys
import importlib
from pathlib import Path


def check_python_version():
    """Verificar versión de Python."""
    print("Verificando versión de Python...")
    version = sys.version_info

    if version.major == 3 and version.minor >= 11:
        print(f"  ✓ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"  ✗ Python {version.major}.{version.minor}.{version.micro} (se requiere 3.11+)")
        return False


def check_dependencies():
    """Verificar que las dependencias están instaladas."""
    print("\nVerificando dependencias...")

    required = {
        'yfinance': 'yfinance',
        'pandas': 'pandas',
        'numpy': 'numpy',
        'matplotlib': 'matplotlib',
        'seaborn': 'seaborn',
        'tqdm': 'tqdm',
        'pytest': 'pytest',
    }

    all_ok = True

    for package, import_name in required.items():
        try:
            mod = importlib.import_module(import_name)
            version = getattr(mod, '__version__', 'unknown')
            print(f"  ✓ {package:20s} {version}")
        except ImportError:
            print(f"  ✗ {package:20s} NO INSTALADO")
            all_ok = False

    return all_ok


def check_project_structure():
    """Verificar estructura de directorios."""
    print("\nVerificando estructura de directorios...")

    required_dirs = [
        'data',
        'notebooks',
        'tests',
        'logs',
    ]

    all_ok = True

    for dir_name in required_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists() and dir_path.is_dir():
            print(f"  ✓ /{dir_name}/")
        else:
            print(f"  ✗ /{dir_name}/ NO EXISTE")
            all_ok = False

    return all_ok


def check_project_files():
    """Verificar archivos principales del proyecto."""
    print("\nVerificando archivos principales...")

    required_files = [
        'config.py',
        'data_collector.py',
        'screener.py',
        'portfolio_builder.py',
        'main.py',
        'requirements.txt',
        'README.md',
    ]

    all_ok = True

    for file_name in required_files:
        file_path = Path(file_name)
        if file_path.exists() and file_path.is_file():
            size_kb = file_path.stat().st_size / 1024
            print(f"  ✓ {file_name:30s} ({size_kb:.1f} KB)")
        else:
            print(f"  ✗ {file_name:30s} NO EXISTE")
            all_ok = False

    return all_ok


def check_imports():
    """Verificar que los módulos del proyecto se pueden importar."""
    print("\nVerificando módulos del proyecto...")

    modules = [
        'config',
        'data_collector',
        'screener',
        'portfolio_builder',
    ]

    all_ok = True

    for module_name in modules:
        try:
            importlib.import_module(module_name)
            print(f"  ✓ {module_name}")
        except Exception as e:
            print(f"  ✗ {module_name}: {str(e)}")
            all_ok = False

    return all_ok


def check_config():
    """Verificar configuración."""
    print("\nVerificando configuración...")

    try:
        from config import (
            SP500_TICKERS,
            EUROPEAN_TICKERS,
            VALUE_PARAMS,
            MOMENTUM_PARAMS,
            QUALITY_PARAMS,
            DB_PATH,
        )

        print(f"  ✓ Tickers S&P 500: {len(SP500_TICKERS)}")
        print(f"  ✓ Tickers Europa: {len(EUROPEAN_TICKERS)}")
        print(f"  ✓ Total tickers: {len(SP500_TICKERS) + len(EUROPEAN_TICKERS)}")
        print(f"  ✓ Parámetros Value: {len(VALUE_PARAMS)} configurados")
        print(f"  ✓ Parámetros Momentum: {len(MOMENTUM_PARAMS)} configurados")
        print(f"  ✓ Parámetros Quality: {len(QUALITY_PARAMS)} configurados")
        print(f"  ✓ Base de datos: {DB_PATH}")

        return True

    except Exception as e:
        print(f"  ✗ Error en config: {str(e)}")
        return False


def check_database():
    """Verificar base de datos."""
    print("\nVerificando base de datos...")

    try:
        from config import DB_PATH
        import sqlite3

        if Path(DB_PATH).exists():
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()

            # Verificar tablas
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]

            print(f"  ✓ Base de datos existe: {DB_PATH}")
            print(f"  ✓ Tablas encontradas: {', '.join(tables)}")

            # Contar registros
            for table in ['stocks', 'prices', 'fundamentals']:
                if table in tables:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    print(f"  ✓ {table}: {count} registros")

            conn.close()
            return True
        else:
            print(f"  ⚠ Base de datos no existe (se creará en primera ejecución)")
            print(f"    Ejecuta: python data_collector.py")
            return True  # No es un error crítico

    except Exception as e:
        print(f"  ✗ Error con base de datos: {str(e)}")
        return False


def run_quick_test():
    """Ejecutar test rápido de funcionalidad básica."""
    print("\nEjecutando test rápido...")

    try:
        from config import SP500_TICKERS
        from screener import StockScreener

        # Crear screener
        screener = StockScreener()
        print("  ✓ Screener inicializado")

        # Verificar que puede acceder a la base de datos
        try:
            data = screener._get_stock_data()
            if len(data) > 0:
                print(f"  ✓ Datos disponibles: {len(data)} acciones")
            else:
                print("  ⚠ Base de datos vacía (ejecuta data_collector.py primero)")
        except:
            print("  ⚠ Base de datos vacía (ejecuta data_collector.py primero)")

        return True

    except Exception as e:
        print(f"  ✗ Error en test: {str(e)}")
        return False


def main():
    """Ejecutar todas las verificaciones."""
    print("\n" + "=" * 80)
    print("VERIFICACIÓN DE CONFIGURACIÓN - Análisis Cuantitativo")
    print("=" * 80 + "\n")

    results = []

    # Ejecutar todas las verificaciones
    results.append(("Python Version", check_python_version()))
    results.append(("Dependencies", check_dependencies()))
    results.append(("Project Structure", check_project_structure()))
    results.append(("Project Files", check_project_files()))
    results.append(("Module Imports", check_imports()))
    results.append(("Configuration", check_config()))
    results.append(("Database", check_database()))
    results.append(("Quick Test", run_quick_test()))

    # Resumen
    print("\n" + "=" * 80)
    print("RESUMEN")
    print("=" * 80 + "\n")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for check_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status:8s} {check_name}")

    print(f"\nResultado: {passed}/{total} verificaciones pasadas")

    if passed == total:
        print("\n✓ ¡Todo listo! El proyecto está correctamente configurado.")
        print("\nPróximos pasos:")
        print("  1. Ejecuta 'python data_collector.py' para descargar datos")
        print("  2. O ejecuta 'python main.py' para el pipeline completo")
        print("  3. O abre 'notebooks/analysis.ipynb' para análisis visual")
        return 0
    else:
        print("\n✗ Hay problemas con la configuración.")
        print("\nPasos para solucionar:")
        print("  1. Asegúrate de estar en el entorno virtual: source venv/bin/activate")
        print("  2. Instala las dependencias: pip install -r requirements.txt")
        print("  3. Verifica que estás en el directorio correcto")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
