#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import threading
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Tuple

# ============================================================
# METADATOS DEL PROGRAMA
# ============================================================
PROGRAM_NAME = "autospeedtest"
AUTHOR = "A Tu Manera Digital - Fernando Gallarday"
CO_AUTHOR = "Deepseek V4"
VERSION = "1.1.0"
DESCRIPTION = "Speedtest automático con logging periódico de IP, ISP, ping, descarga y carga"

# ============================================================
# CONFIGURACIÓN POR DEFECTO
# ============================================================
DEFAULT_INTERVAL_MINUTES = 20
DEFAULT_OUTPUT_FILE = "speedtest_log.csv"
DEFAULT_DB_FILE = "./data/speedtest_state.sqlite"

# ============================================================
# SQL TABLES (con ISP/ASN)
# ============================================================
STATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS speedtest_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_time TEXT NOT NULL,
    ip_publica TEXT,
    isp TEXT,
    asn TEXT,
    isp_country TEXT,
    ping_ms REAL,
    download_mbps REAL,
    upload_mbps REAL,
    test_duration_seconds REAL,
    success INTEGER DEFAULT 1,
    error_message TEXT,
    raw_sha256 TEXT,
    json_path TEXT,
    UNIQUE(execution_time)
)
"""

INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_st_exec_time ON speedtest_state (execution_time)",
    "CREATE INDEX IF NOT EXISTS idx_st_success ON speedtest_state (success)",
    "CREATE INDEX IF NOT EXISTS idx_st_isp ON speedtest_state (isp)",
]


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================
def build_argument_parser(description: str = None) -> argparse.ArgumentParser:
    if description is None:
        description = DESCRIPTION
    parser = argparse.ArgumentParser(
        prog=PROGRAM_NAME,
        description=f"{description}\n\nAutor: {AUTHOR}\nCo-autor: {CO_AUTHOR}",
        epilog=f"Ejemplo: {PROGRAM_NAME} --interval 10 --output mi_log.csv"
    )
    parser.add_argument("--version", action="version", version=f"{PROGRAM_NAME} {VERSION}")
    return parser


def get_public_ip() -> str:
    """Obtiene la IP pública usando comandos del sistema sin dependencias externas"""
    try:
        if os.name == 'nt':
            result = subprocess.run(
                ["curl", "-s", "ifconfig.me"],
                capture_output=True, text=True, timeout=10
            )
        else:
            result = subprocess.run(
                ["curl", "-s", "ifconfig.me"],
                capture_output=True, text=True, timeout=10
            )
        ip = result.stdout.strip()
        if re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", ip):
            return ip
        raise ValueError("Respuesta no válida")
    except Exception:
        try:
            if os.name == 'nt':
                result = subprocess.run(
                    ["ping", "-n", "1", "google.com"],
                    capture_output=True, text=True, timeout=10
                )
                match = re.search(r"Respondiendo desde (\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", result.stdout)
                if match:
                    return match.group(1)
            else:
                result = subprocess.run(
                    ["ping", "-c", "1", "google.com"],
                    capture_output=True, text=True, timeout=10
                )
                match = re.search(r"from (\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", result.stdout)
                if match:
                    return match.group(1)
            return "NO_DISPONIBLE"
        except Exception:
            return "ERROR_OBTENER_IP"


def get_ip_details(ip: str) -> Dict[str, str]:
    """Obtiene ISP, ASN, país y organización usando ip-api.com (sin dependencias adicionales)"""
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,isp,org,as,country,city"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            if data.get('status') == 'success':
                return {
                    'isp': data.get('isp', 'Desconocido'),
                    'organization': data.get('org', 'Desconocido'),
                    'asn': data.get('as', 'Desconocido'),
                    'country': data.get('country', 'Desconocido'),
                    'city': data.get('city', 'Desconocido')
                }
            else:
                return {'error': data.get('message', 'Error en API'), 'isp': 'No disponible', 'asn': 'No disponible'}
    except Exception as e:
        return {'error': str(e), 'isp': 'No disponible', 'asn': 'No disponible', 'country': 'No disponible'}


def run_speedtest_cli() -> Tuple[float, float, float, float]:
    try:
        subprocess.run(["speedtest-cli", "--version"], capture_output=True, check=True)
        start_time = time.time()
        result = subprocess.run(
            ["speedtest-cli", "--simple"],
            capture_output=True, text=True, timeout=45
        )
        duration = time.time() - start_time
        output = result.stdout

        ping_match = re.search(r"Ping:\s+(\d+\.?\d*)", output)
        download_match = re.search(r"Download:\s+(\d+\.?\d*)", output)
        upload_match = re.search(r"Upload:\s+(\d+\.?\d*)", output)

        ping = float(ping_match.group(1)) if ping_match else 0.0
        download = float(download_match.group(1)) if download_match else 0.0
        upload = float(upload_match.group(1)) if upload_match else 0.0

        return ping, download, upload, duration
    except Exception as e:
        raise RuntimeError(f"speedtest-cli no disponible o error: {e}")


def run_fallback_measure() -> Tuple[float, float, float, float]:
    try:
        start_time = time.time()
        if os.name == 'nt':
            result = subprocess.run(
                ["ping", "-n", "4", "google.com"],
                capture_output=True, text=True, timeout=15
            )
            match = re.search(r"Media = (\d+)ms", result.stdout)
            ping = float(match.group(1)) if match else 0.0
        else:
            result = subprocess.run(
                ["ping", "-c", "4", "google.com"],
                capture_output=True, text=True, timeout=15
            )
            match = re.search(r"avg.*?(\d+\.?\d*)", result.stdout)
            ping = float(match.group(1)) if match else 0.0
        duration = time.time() - start_time
        return ping, -1.0, -1.0, duration
    except Exception:
        return 0.0, -1.0, -1.0, 0.0


def measure_speed() -> Tuple[float, float, float, float, str]:
    try:
        ping, download, upload, duration = run_speedtest_cli()
        return ping, download, upload, duration, ""
    except Exception as e:
        try:
            ping, download, upload, duration = run_fallback_measure()
            return ping, download, upload, duration, f"MODO_FALLBACK: {e}"
        except Exception as e2:
            return 0.0, -1.0, -1.0, 0.0, f"ERROR: {e2}"


def write_json(path: Path, data: Dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=str)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def save_to_csv(output_file: Path, execution_time: str, ip: str, isp: str, asn: str, country: str,
                ping: float, download: float, upload: float, duration: float, error: str) -> None:
    exists = output_file.exists()
    with open(output_file, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow([
                "Fecha/Hora", "IP Pública", "ISP", "ASN", "País",
                "Ping (ms)", "Descarga (Mbps)", "Carga (Mbps)", "Duración (s)", "Error"
            ])
        writer.writerow([
            execution_time, ip, isp, asn, country,
            f"{ping:.2f}",
            f"{download:.2f}" if download >= 0 else "N/D",
            f"{upload:.2f}" if upload >= 0 else "N/D",
            f"{duration:.2f}", error
        ])


def save_to_sqlite(db_path: Path, execution_time: str, ip: str, isp: str, asn: str, country: str,
                   ping: float, download: float, upload: float, duration: float,
                   error: str, sha256: str, json_path: str) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    cur.execute(STATE_TABLE_SQL)
    for idx_sql in INDEXES:
        cur.execute(idx_sql)

    success = 1 if not error or "ERROR" not in error else 0

    cur.execute(
        """
        INSERT OR REPLACE INTO speedtest_state (
            execution_time, ip_publica, isp, asn, isp_country,
            ping_ms, download_mbps, upload_mbps, test_duration_seconds,
            success, error_message, raw_sha256, json_path
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (execution_time, ip, isp, asn, country, ping, download, upload, duration, success, error, sha256, json_path)
    )
    conn.commit()
    conn.close()


def generate_report(db_path: Path, period: str, output_file: Path,
                   start_date: str = None, end_date: str = None) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    period_map = {
        'hora': '%Y-%m-%d %H:00:00',
        'dia': '%Y-%m-%d',
        'semana': '%Y-%W',
        'mes': '%Y-%m'
    }

    if period not in period_map:
        raise ValueError(f"Período inválido. Use: {', '.join(period_map.keys())}")

    date_filter = ""
    params = []
    if start_date:
        date_filter += " AND execution_time >= ?"
        params.append(start_date)
    if end_date:
        date_filter += " AND execution_time <= ?"
        params.append(end_date)

    query = f"""
    WITH valid_data AS (
        SELECT 
            execution_time,
            CASE WHEN download_mbps > 0 THEN download_mbps ELSE NULL END as download_mbps_valid,
            CASE WHEN upload_mbps > 0 THEN upload_mbps ELSE NULL END as upload_mbps_valid,
            ping_ms,
            strftime('{period_map[period]}', execution_time) as period_key
        FROM speedtest_state
        WHERE success = 1 
        AND execution_time IS NOT NULL
        {date_filter}
    )
    SELECT 
        period_key as periodo,
        COUNT(*) as total_pruebas,
        ROUND(AVG(ping_ms), 2) as ping_promedio,
        ROUND(MIN(ping_ms), 2) as ping_minimo,
        ROUND(MAX(ping_ms), 2) as ping_maximo,
        ROUND(AVG(download_mbps_valid), 2) as descarga_promedio,
        ROUND(MAX(download_mbps_valid), 2) as descarga_maxima,
        ROUND(MIN(download_mbps_valid), 2) as descarga_minima,
        ROUND(AVG(upload_mbps_valid), 2) as carga_promedio,
        ROUND(MAX(upload_mbps_valid), 2) as carga_maxima,
        ROUND(MIN(upload_mbps_valid), 2) as carga_minima
    FROM valid_data
    GROUP BY period_key
    ORDER BY period_key DESC
    """

    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()

    if not rows:
        print(f"No hay datos en el período especificado")
        conn.close()
        return

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            "Periodo", "Total Pruebas", "Ping Prom (ms)", "Ping Min (ms)", "Ping Max (ms)",
            "Descarga Prom (Mbps)", "Descarga Max (Mbps)", "Descarga Min (Mbps)",
            "Carga Prom (Mbps)", "Carga Max (Mbps)", "Carga Min (Mbps)"
        ])
        for row in rows:
            writer.writerow([
                row['periodo'], row['total_pruebas'],
                row['ping_promedio'] if row['ping_promedio'] else "N/D",
                row['ping_minimo'] if row['ping_minimo'] else "N/D",
                row['ping_maximo'] if row['ping_maximo'] else "N/D",
                row['descarga_promedio'] if row['descarga_promedio'] else "N/D",
                row['descarga_maxima'] if row['descarga_maxima'] else "N/D",
                row['descarga_minima'] if row['descarga_minima'] else "N/D",
                row['carga_promedio'] if row['carga_promedio'] else "N/D",
                row['carga_maxima'] if row['carga_maxima'] else "N/D",
                row['carga_minima'] if row['carga_minima'] else "N/D"
            ])
    conn.close()
    print(f"✅ Reporte generado: {output_file}")


def run_single_test(args: argparse.Namespace) -> Dict[str, Any]:
    execution_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[{execution_time}] Iniciando test de velocidad...")

    ip = get_public_ip() if not args.no_ip else "NO_REGISTRADA"
    print(f"  IP Pública: {ip}")

    isp = "No registrado"
    asn = "No registrado"
    country = "No registrado"

    if ip and ip not in ["NO_DISPONIBLE", "ERROR_OBTENER_IP", "NO_REGISTRADA"] and not args.no_isp:
        print("  Consultando información del ISP...")
        details = get_ip_details(ip)
        isp = details.get('isp', 'Desconocido')
        asn = details.get('asn', 'Desconocido')
        country = details.get('country', 'Desconocido')
        print(f"  ISP: {isp}")
        print(f"  ASN: {asn}")
        print(f"  País: {country}")

    ping, download, upload, duration, error = measure_speed()

    print(f"  Ping: {ping:.2f} ms")
    if download >= 0:
        print(f"  Descarga: {download:.2f} Mbps")
    else:
        print(f"  Descarga: No disponible (instala speedtest-cli)")
    if upload >= 0:
        print(f"  Carga: {upload:.2f} Mbps")
    else:
        print(f"  Carga: No disponible (instala speedtest-cli)")
    print(f"  Duración: {duration:.2f} segundos")

    json_path_str = ""
    sha256 = "no_json"
    if args.json_output:
        json_path = Path(args.json_output) / execution_time.replace(":", "-") / "speedtest_result.json"
        json_data = {
            "execution_time": execution_time,
            "ip_publica": ip,
            "isp": isp,
            "asn": asn,
            "country": country,
            "ping_ms": ping,
            "download_mbps": download,
            "upload_mbps": upload,
            "duration_seconds": duration,
            "error": error,
            "program": PROGRAM_NAME,
            "version": VERSION,
            "author": AUTHOR
        }
        sha256 = write_json(json_path, json_data)
        json_path_str = str(json_path)

    save_to_csv(Path(args.output), execution_time, ip, isp, asn, country,
                ping, download, upload, duration, error)
    save_to_sqlite(Path(args.db), execution_time, ip, isp, asn, country,
                   ping, download, upload, duration, error, sha256, json_path_str)

    print(f"  Resultado guardado en: {args.output}")
    return {
        "execution_time": execution_time,
        "ip": ip,
        "isp": isp,
        "asn": asn,
        "country": country,
        "ping": ping,
        "download": download,
        "upload": upload,
        "duration": duration,
        "error": error
    }


def run_periodic(args: argparse.Namespace) -> None:
    def schedule():
        while True:
            time.sleep(args.interval * 60)
            run_single_test(args)

    thread = threading.Thread(target=schedule, daemon=True)
    thread.start()


def main() -> int:
    parser = build_argument_parser()
    parser.add_argument("--interval", "-i", type=int, default=DEFAULT_INTERVAL_MINUTES,
                        help=f"Intervalo entre tests en minutos (default: {DEFAULT_INTERVAL_MINUTES})")
    parser.add_argument("--output", "-o", type=str, default=DEFAULT_OUTPUT_FILE,
                        help=f"Archivo CSV de salida (default: {DEFAULT_OUTPUT_FILE})")
    parser.add_argument("--db", type=str, default=DEFAULT_DB_FILE,
                        help=f"Archivo SQLite de estado (default: {DEFAULT_DB_FILE})")
    parser.add_argument("--json-output", type=str, default=None,
                        help="Directorio para guardar JSON detallado")
    parser.add_argument("--no-ip", action="store_true",
                        help="No registrar IP pública (por privacidad)")
    parser.add_argument("--no-isp", action="store_true",
                        help="No consultar ISP/ASN (más rápido y privado)")
    parser.add_argument("--once", action="store_true",
                        help="Ejecutar una sola vez y salir")

    parser.add_argument("--report", type=str, default=None,
                        help="Generar reporte con estadísticas (ej: --report reporte.csv)")
    parser.add_argument("--period", type=str, default="dia",
                        choices=['hora', 'dia', 'semana', 'mes'],
                        help="Período para el reporte: hora, dia, semana, mes (default: dia)")
    parser.add_argument("--start-date", type=str, default=None,
                        help="Fecha inicio para filtrar reporte (formato: YYYY-MM-DD)")
    parser.add_argument("--end-date", type=str, default=None,
                        help="Fecha fin para filtrar reporte (formato: YYYY-MM-DD)")
    parser.add_argument("--stats", action="store_true",
                        help="Mostrar estadísticas rápidas en consola")

    args = parser.parse_args()

    print(f"{PROGRAM_NAME} v{VERSION}")
    print(f"Autor: {AUTHOR}")
    print(f"Co-autor: {CO_AUTHOR}")

    if args.report:
        db_path = Path(args.db)
        if not db_path.exists():
            print(f"❌ Error: No existe la base de datos {db_path}")
            return 1
        generate_report(db_path, args.period, Path(args.report), args.start_date, args.end_date)
        return 0

    if args.stats:
        db_path = Path(args.db)
        if not db_path.exists():
            print(f"❌ Error: No existe la base de datos {db_path}")
            return 1
        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()
        cur.execute("""
            SELECT 
                COUNT(*) as total_tests,
                AVG(CASE WHEN download_mbps > 0 THEN download_mbps END) as avg_download,
                AVG(CASE WHEN upload_mbps > 0 THEN upload_mbps END) as avg_upload,
                AVG(ping_ms) as avg_ping,
                MAX(download_mbps) as max_download
            FROM speedtest_state WHERE success = 1
        """)
        stats = cur.fetchone()
        print("\n📊 ESTADÍSTICAS RÁPIDAS")
        print("=" * 40)
        print(f"Total de pruebas: {stats[0]}")
        print(f"Descarga promedio: {stats[1]:.2f} Mbps" if stats[1] else "Descarga: N/D")
        print(f"Carga promedio: {stats[2]:.2f} Mbps" if stats[2] else "Carga: N/D")
        print(f"Ping promedio: {stats[3]:.2f} ms" if stats[3] else "Ping: N/D")
        print(f"Máxima descarga: {stats[4]:.2f} Mbps" if stats[4] else "N/D")
        conn.close()
        return 0

    print(f"Intervalo configurado: {args.interval} minutos")
    print("Presiona Ctrl+C para detener\n")

    try:
        run_single_test(args)
        if not args.once:
            run_periodic(args)
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        print("\n⏹️  Programa detenido por el usuario")
        return 0
    except Exception as e:
        print(f"\n❌ Error fatal: {e}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
