# Instrucciones de Cron - Actualización Automática

## ✅ Estado Actual

**Cron job ACTIVO:** Actualización automática configurada

**Horario actual:** Lunes a Viernes a las 6:00 PM

---

## 📋 Comandos Útiles

### Ver tus cron jobs activos:
```bash
crontab -l
```

### Editar horario:
```bash
crontab -e
```

### Ver logs de actualizaciones:
```bash
tail -f /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log
```

### Ver últimas 50 líneas de logs:
```bash
tail -50 /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log
```

### Probar actualización manualmente:
```bash
/Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh
```

---

## ⏰ Cambiar Horario

Para cambiar el horario, ejecuta `crontab -e` y modifica la primera parte de la línea:

### Ejemplos de horarios:

**Lunes a Viernes a las 6 PM** (actual):
```
0 18 * * 1-5 /Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh >> /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log 2>&1
```

**Todos los días a las 6 PM:**
```
0 18 * * * /Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh >> /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log 2>&1
```

**Todos los días a las 10 PM:**
```
0 22 * * * /Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh >> /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log 2>&1
```

**Lunes a Viernes a las 5 PM:**
```
0 17 * * 1-5 /Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh >> /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log 2>&1
```

**Cada 12 horas:**
```
0 */12 * * * /Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh >> /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log 2>&1
```

---

## 🔧 Formato de Cron

```
* * * * * comando
│ │ │ │ │
│ │ │ │ └─── Día de la semana (0-7, donde 0 y 7 son domingo)
│ │ │ └───── Mes (1-12)
│ │ └─────── Día del mes (1-31)
│ └───────── Hora (0-23)
└─────────── Minuto (0-59)
```

**Valores especiales:**
- `*` = Cualquier valor
- `*/n` = Cada n unidades
- `1-5` = Lunes a Viernes
- `0,12` = A las 0 y 12

---

## ⚠️ Desactivar Actualización Automática

Si quieres desactivar la actualización automática:

```bash
crontab -r
```

**ADVERTENCIA:** Esto eliminará TODOS tus cron jobs.

Para eliminar solo este job, ejecuta `crontab -e` y borra la línea.

---

## 🐛 Solución de Problemas

### El cron no se ejecuta:

1. **Verificar que cron esté activo:**
   ```bash
   crontab -l
   ```

2. **Verificar permisos del script:**
   ```bash
   ls -l /Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh
   ```
   Debe mostrar: `-rwxr-xr-x` (ejecutable)

3. **Revisar logs del sistema:**
   ```bash
   tail -f /var/log/system.log | grep cron
   ```

4. **Probar el script manualmente:**
   ```bash
   /Users/christianbenjumeaulfsparre/quant-analysis/update_data.sh
   ```

### macOS puede pedir permisos:

En macOS, cron puede necesitar permisos de "Full Disk Access":
1. Abre **System Preferences** > **Security & Privacy** > **Privacy**
2. Selecciona **Full Disk Access**
3. Añade `/usr/sbin/cron`

---

## 📊 Próxima Ejecución

Para calcular cuándo será la próxima ejecución:

**Configuración actual:** Lunes a Viernes a las 6:00 PM

Si hoy es:
- **Lunes-Jueves:** Mañana a las 6 PM
- **Viernes:** El próximo Lunes a las 6 PM
- **Sábado/Domingo:** El próximo Lunes a las 6 PM

---

## ✅ Verificación

Después de la primera ejecución automática, verifica:

```bash
# Ver si se ejecutó
cat /Users/christianbenjumeaulfsparre/quant-analysis/logs/cron_updates.log

# Ver datos actualizados
sqlite3 /Users/christianbenjumeaulfsparre/quant-analysis/data/stocks.db "SELECT MAX(date) FROM prices;"
```
