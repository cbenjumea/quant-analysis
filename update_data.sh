#!/bin/bash
# Script de actualización automática de datos de mercado
# Se ejecuta automáticamente vía cron

# Cambiar al directorio del proyecto
cd /Users/christianbenjumeaulfsparre/quant-analysis

# Activar entorno virtual
source venv/bin/activate

# Ejecutar actualización
python -c "from data_collector import DataCollector; c = DataCollector(); c.update_data(); c.close()"

# Log de finalización
echo "Actualización completada: $(date)" >> logs/cron_updates.log
