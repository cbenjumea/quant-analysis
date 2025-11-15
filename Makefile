# Makefile para el proyecto de Análisis Cuantitativo

.PHONY: help install setup check test clean data screen portfolio run notebook examples

help:
	@echo "Análisis Cuantitativo - Comandos disponibles:"
	@echo ""
	@echo "  make install    - Instalar dependencias"
	@echo "  make setup      - Configurar entorno completo"
	@echo "  make check      - Verificar configuración"
	@echo "  make test       - Ejecutar tests"
	@echo "  make clean      - Limpiar archivos temporales"
	@echo ""
	@echo "  make data       - Descargar datos históricos"
	@echo "  make update     - Actualizar datos recientes"
	@echo "  make screen     - Ejecutar screening"
	@echo "  make portfolio  - Construir portfolio"
	@echo "  make run        - Pipeline completo"
	@echo ""
	@echo "  make notebook   - Abrir Jupyter notebook"
	@echo "  make examples   - Ejecutar ejemplos"
	@echo ""

install:
	@echo "Instalando dependencias..."
	pip install -r requirements.txt
	@echo "✓ Instalación completada"

setup:
	@echo "Configurando entorno..."
	python3.11 -m venv venv
	@echo "✓ Entorno virtual creado"
	@echo ""
	@echo "Ahora ejecuta:"
	@echo "  source venv/bin/activate  (en macOS/Linux)"
	@echo "  venv\\Scripts\\activate      (en Windows)"
	@echo "  make install"

check:
	@echo "Verificando configuración..."
	python check_setup.py

test:
	@echo "Ejecutando tests..."
	pytest tests/ -v

test-cov:
	@echo "Ejecutando tests con cobertura..."
	pytest tests/ --cov=. --cov-report=html --cov-report=term
	@echo "Reporte HTML disponible en htmlcov/index.html"

clean:
	@echo "Limpiando archivos temporales..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov/
	rm -f .coverage
	@echo "✓ Limpieza completada"

data:
	@echo "Descargando datos históricos..."
	@echo "⚠ Esto puede tomar 15-30 minutos"
	python data_collector.py

update:
	@echo "Actualizando datos recientes..."
	python main.py --update-only --skip-data
	python -c "from data_collector import DataCollector; c = DataCollector(); c.update_data(); c.close()"

screen:
	@echo "Ejecutando screening de acciones..."
	python screener.py

portfolio:
	@echo "Construyendo portfolio..."
	python portfolio_builder.py

run:
	@echo "Ejecutando pipeline completo..."
	python main.py

run-update:
	@echo "Ejecutando pipeline con actualización..."
	python main.py --update-only

run-skip:
	@echo "Ejecutando pipeline sin descargar datos..."
	python main.py --skip-data

notebook:
	@echo "Abriendo Jupyter notebook..."
	jupyter notebook notebooks/analysis.ipynb

examples:
	@echo "Ejecutando ejemplos..."
	python examples.py

lint:
	@echo "Ejecutando linters..."
	-flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	-pylint *.py

format:
	@echo "Formateando código..."
	black *.py tests/*.py

type-check:
	@echo "Verificando tipos..."
	mypy *.py --ignore-missing-imports

quality: lint type-check
	@echo "✓ Verificación de calidad completada"

db-reset:
	@echo "⚠ ADVERTENCIA: Esto eliminará toda la base de datos"
	@read -p "¿Estás seguro? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	rm -f data/stocks.db
	@echo "✓ Base de datos eliminada. Ejecuta 'make data' para recrearla"

quick-start:
	@echo "╔════════════════════════════════════════════════════════════╗"
	@echo "║         INICIO RÁPIDO - Análisis Cuantitativo             ║"
	@echo "╚════════════════════════════════════════════════════════════╝"
	@echo ""
	@echo "1. Verificar configuración:"
	@make check
	@echo ""
	@echo "2. ¿Descargar datos ahora? (Toma 15-30 min)"
	@read -p "   Continuar (y/N): " confirm && [ "$$confirm" = "y" ] && make data || echo "   Saltando descarga de datos"
	@echo ""
	@echo "3. Ejecutar análisis:"
	@make run-skip
	@echo ""
	@echo "✓ ¡Listo! Revisa los archivos en /data/"

info:
	@echo "Información del proyecto:"
	@echo "  Python: $$(python --version)"
	@echo "  Archivos Python: $$(find . -name '*.py' | wc -l)"
	@echo "  Tests: $$(find tests/ -name 'test_*.py' | wc -l)"
	@echo "  Líneas de código: $$(find . -name '*.py' -not -path './venv/*' | xargs wc -l | tail -1)"
	@if [ -f data/stocks.db ]; then \
		echo "  Base de datos: $$(ls -lh data/stocks.db | awk '{print $$5}')"; \
	else \
		echo "  Base de datos: No existe"; \
	fi
