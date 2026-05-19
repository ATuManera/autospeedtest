# Auto Speedtest

[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.6%2B-blue.svg)](autospeedtest.py)
[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](autospeedtest.py)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)](autospeedtest.py)

**Autor:** A Tu Manera Digital - Fernando Gallarday  
**Co-autor:** Deepseek V4  
**Versión:** 1.1.0

Speedtest automático que registra periódicamente la IP pública, ISP, ASN, ping, velocidad de descarga y carga. Genera logs en CSV y SQLite con un sistema avanzado de reportes estadísticos por hora, día, semana o mes.

## Características

- ✅ **Sin dependencias obligatorias** — usa solo biblioteca estándar de Python
- ✅ Funciona en **Windows, macOS y Linux**
- ✅ Ejecución automática cada X minutos (por defecto 20)
- ✅ Registra **IP pública, ISP, ASN y país** via ip-api.com
- ✅ Mide **ping, descarga y carga** con speedtest-cli (o fallback a ping)
- ✅ Guarda en **CSV** — formato fácil de analizar en Excel o pandas
- ✅ Guarda en **SQLite** — histórico completo consultable con SQL
- ✅ **Reportes estadísticos** por hora / día / semana / mes
- ✅ Filtro por rango de fechas (`--start-date`, `--end-date`)
- ✅ Estadísticas rápidas en consola (`--stats`)
- ✅ Modo **una sola ejecución** (`--once`)
- ✅ Modo **privado**: omite IP (`--no-ip`) o ISP/ASN (`--no-isp`)
- ✅ Exportación detallada a **JSON** por medición (`--json-output`)

## Requisitos

Python 3.6 o superior. Sin dependencias externas obligatorias.

Para mediciones completas de descarga y carga instala `speedtest-cli`:

```bash
pip install speedtest-cli
```

Sin `speedtest-cli` el programa funciona en modo fallback: registra ping via `ping` del sistema y marca descarga/carga como `N/D`.

## Instalación

### Desde el código fuente

```bash
git clone https://github.com/ATuManera/autospeedtest.git
cd autospeedtest
python autospeedtest.py --help
```

### Como módulo ejecutable

```bash
python autospeedtest.py --interval 20 --output speedtest_log.csv
```

## Uso Básico

```bash
# Ejecutar cada 20 minutos (valor por defecto)
python autospeedtest.py

# Ejecutar cada 5 minutos
python autospeedtest.py --interval 5

# Ejecutar una sola vez y salir
python autospeedtest.py --once

# Guardar en archivo personalizado
python autospeedtest.py --output mi_conexion.csv

# No registrar IP pública (privacidad)
python autospeedtest.py --no-ip

# No consultar ISP/ASN (más rápido y privado)
python autospeedtest.py --no-isp

# Guardar JSON detallado por medición
python autospeedtest.py --json-output ./data/raw_json
```

## Reportes Estadísticos

Los reportes leen desde la base de datos SQLite y calculan estadísticas agregadas por período.

### Reporte por día (default)

```bash
python autospeedtest.py --report resumen_diario.csv
```

### Reporte por hora

```bash
python autospeedtest.py --report analisis_horas.csv --period hora
```

### Reporte por semana

```bash
python autospeedtest.py --report rendimiento_semanal.csv --period semana
```

### Reporte por mes

```bash
python autospeedtest.py --report metricas_mensuales.csv --period mes
```

### Reporte con filtro de fechas

```bash
# Desde una fecha específica
python autospeedtest.py --report ultima_semana.csv --start-date 2025-03-01

# Rango completo
python autospeedtest.py --report marzo_2025.csv --start-date 2025-03-01 --end-date 2025-03-31

# Por semana con filtro
python autospeedtest.py --report semana_12.csv --period semana --start-date 2025-03-17
```

## Estadísticas Rápidas en Consola

```bash
python autospeedtest.py --stats
```

Ejemplo de salida:

```text
📊 ESTADÍSTICAS RÁPIDAS
========================================
Total de pruebas: 156
Descarga promedio: 87.34 Mbps
Carga promedio: 12.56 Mbps
Ping promedio: 23.45 ms
Máxima descarga: 245.67 Mbps
```

## Formato de Reportes CSV

Los reportes generan las siguientes columnas:

| Columna | Descripción |
|---|---|
| `Periodo` | Intervalo agrupado (hora, día, semana o mes) |
| `Total Pruebas` | Cantidad de tests exitosos en el período |
| `Ping Prom (ms)` | Ping promedio en milisegundos |
| `Ping Min (ms)` | Ping mínimo registrado |
| `Ping Max (ms)` | Ping máximo registrado |
| `Descarga Prom (Mbps)` | Velocidad de descarga promedio |
| `Descarga Max (Mbps)` | Velocidad de descarga máxima |
| `Descarga Min (Mbps)` | Velocidad de descarga mínima |
| `Carga Prom (Mbps)` | Velocidad de carga promedio |
| `Carga Max (Mbps)` | Velocidad de carga máxima |
| `Carga Min (Mbps)` | Velocidad de carga mínima |

El log principal `speedtest_log.csv` registra por cada test:

| Columna | Descripción |
|---|---|
| `Fecha/Hora` | Timestamp de la medición (`YYYY-MM-DD HH:MM:SS`) |
| `IP Pública` | IP pública detectada |
| `ISP` | Nombre del proveedor de Internet |
| `ASN` | Número de sistema autónomo |
| `País` | País del ISP según ip-api.com |
| `Ping (ms)` | Latencia en milisegundos |
| `Descarga (Mbps)` | Velocidad de descarga |
| `Carga (Mbps)` | Velocidad de carga |
| `Duración (s)` | Tiempo total del test |
| `Error` | Mensaje de error o modo fallback |

## Ejemplos Prácticos

### Monitoreo de calidad por horas

```bash
# Después de 24 horas de monitoreo
python autospeedtest.py --report analisis_horario.csv --period hora

# Resultado (analisis_horario.csv):
# Periodo,Total Pruebas,Ping Prom (ms),...
# 2025-03-11 00:00:00,3,25.4,82.3,11.2
# 2025-03-11 01:00:00,3,24.1,85.1,12.5
# ...
```

### Comparativa semanal

```bash
python autospeedtest.py --report semana_10_2025.csv --period semana --start-date 2025-03-01

# Resultado: una fila por semana con estadísticas de ping/descarga/carga
```

### Dashboard mensual

```bash
python autospeedtest.py --report dashboard_marzo.csv --period mes \
  --start-date 2025-03-01 --end-date 2025-03-31
```

## Estructura de Archivos

```text
autospeedtest/
├── autospeedtest.py             # Script principal
├── speedtest_log.csv            # Log principal en CSV
├── analisis_horario.csv         # Ejemplo de reporte generado
└── data/
    ├── speedtest_state.sqlite   # Base de datos histórica (SQLite)
    └── raw_json/                # JSON detallados por medición (si --json-output)
```

## Consultas SQL Avanzadas

La base de datos SQLite (`data/speedtest_state.sqlite`) permite consultas directas:

```bash
sqlite3 ./data/speedtest_state.sqlite
```

```sql
-- Velocidad promedio por hora del día
SELECT
    strftime('%H', execution_time) AS hora,
    AVG(download_mbps) AS avg_descarga,
    COUNT(*) AS pruebas
FROM speedtest_state
WHERE download_mbps > 0
GROUP BY hora;

-- Peor rendimiento (top 10 días)
SELECT
    DATE(execution_time) AS dia,
    AVG(download_mbps) AS media,
    MIN(download_mbps) AS peor
FROM speedtest_state
GROUP BY dia
ORDER BY media ASC
LIMIT 10;

-- Tendencias mensuales
SELECT
    strftime('%Y-%m', execution_time) AS mes,
    AVG(download_mbps) AS promedio,
    MAX(download_mbps) AS maximo,
    COUNT(*) AS total
FROM speedtest_state
GROUP BY mes;

-- Historial por ISP
SELECT
    isp,
    AVG(download_mbps) AS descarga_prom,
    COUNT(*) AS pruebas
FROM speedtest_state
WHERE success = 1
GROUP BY isp
ORDER BY descarga_prom DESC;
```

## Automatización

### Con cron (Linux/macOS)

```bash
# Ejecutar cada hora y guardar en log fijo
0 * * * * /usr/bin/python3 /ruta/autospeedtest.py --once --output /var/log/speedtest.csv

# Generar reporte semanal los domingos a medianoche
0 0 * * 0 /usr/bin/python3 /ruta/autospeedtest.py --report /var/reports/semana.csv --period semana
```

### Con Tarea Programada (Windows)

```powershell
# Crear tarea que corre cada 30 minutos
schtasks /create /tn "Speedtest" /tr "C:\Python39\python.exe C:\tools\autospeedtest.py --once" /sc minute /mo 30

# Crear tarea para reporte diario a las 23:55
schtasks /create /tn "Speedtest Report" /tr "C:\Python39\python.exe C:\tools\autospeedtest.py --report C:\reports\dia.csv" /sc daily /st 23:55
```

## Referencia de Opciones

| Opción | Alias | Default | Descripción |
|---|---|---|---|
| `--interval` | `-i` | `20` | Intervalo entre tests en minutos |
| `--output` | `-o` | `speedtest_log.csv` | Archivo CSV de salida |
| `--db` | — | `./data/speedtest_state.sqlite` | Archivo SQLite de estado |
| `--json-output` | — | `None` | Directorio para JSON detallado por medición |
| `--no-ip` | — | `False` | No registrar IP pública |
| `--no-isp` | — | `False` | No consultar ISP/ASN |
| `--once` | — | `False` | Ejecutar una sola vez y salir |
| `--report` | — | `None` | Generar reporte CSV con estadísticas |
| `--period` | — | `dia` | Período: `hora`, `dia`, `semana`, `mes` |
| `--start-date` | — | `None` | Fecha inicio del filtro (`YYYY-MM-DD`) |
| `--end-date` | — | `None` | Fecha fin del filtro (`YYYY-MM-DD`) |
| `--stats` | — | `False` | Mostrar estadísticas rápidas en consola |
| `--version` | — | — | Mostrar versión y salir |

## Solución de Problemas

### Error: "speedtest-cli no disponible"

El programa funciona igual en modo fallback (solo mide ping). Para mediciones completas:

```bash
pip install speedtest-cli
```

### La base de datos no existe al generar reporte

Se crea automáticamente en la primera ejecución. Ejecuta al menos un test antes de usar `--report` o `--stats`:

```bash
python autospeedtest.py --once
```

### Reporte sin datos en el rango especificado

Verifica que existan pruebas en ese rango:

```bash
python autospeedtest.py --stats
```

### IP pública no disponible

Si `curl` no está instalado o hay restricciones de red, el campo se registra como `NO_DISPONIBLE`. Usa `--no-ip` para omitirlo.

## Licencia

MIT License

Copyright (c) 2025 A Tu Manera Digital - Fernando Gallarday

Este proyecto se publica bajo la **MIT License**. Ver `LICENSE` para los términos completos.
