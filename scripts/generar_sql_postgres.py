"""
Genera el SQL completo de la base (esquema + datos actuales):
  - frecanval_db.sql (raíz del proyecto)
  - scripts/sql/frecanval_postgres_todo_en_uno.sql

Ejecutar en la PC que ya tiene la base poblada:

    python scripts/generar_sql_postgres.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

import django

django.setup()

from django.conf import settings

OUT_RAIZ = ROOT / 'frecanval_db.sql'
OUT_SCRIPTS = ROOT / 'scripts' / 'sql' / 'frecanval_postgres_todo_en_uno.sql'
PG_DUMP_CANDIDATES = [
    Path(r'C:\Program Files\PostgreSQL\16\bin\pg_dump.exe'),
    Path(r'C:\Program Files\PostgreSQL\15\bin\pg_dump.exe'),
    Path(r'C:\Program Files\PostgreSQL\14\bin\pg_dump.exe'),
]


def find_pg_dump():
    for ruta in PG_DUMP_CANDIDATES:
        if ruta.exists():
            return ruta
    encontrado = shutil.which('pg_dump')
    if encontrado:
        return Path(encontrado)
    raise RuntimeError('No se encontró pg_dump. Instala PostgreSQL 16 o agrégalo al PATH.')


def volcar():
    db = settings.DATABASES['default']
    pg_dump = find_pg_dump()
    env = os.environ.copy()
    env['PGPASSWORD'] = db.get('PASSWORD') or ''
    env['PGCLIENTENCODING'] = 'UTF8'
    comando = [
        str(pg_dump),
        '--host', str(db.get('HOST') or 'localhost'),
        '--port', str(db.get('PORT') or '5432'),
        '--username', str(db.get('USER') or 'postgres'),
        '--dbname', str(db.get('NAME') or 'frecanval_db'),
        '--no-owner',
        '--no-acl',
        '--inserts',
        '--column-inserts',
        '--encoding=UTF8',
        '--schema=negocio',
        '--schema=sistema',
        '--exclude-table-data=sistema.django_session',
    ]
    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        env=env,
    )
    if resultado.returncode != 0:
        raise RuntimeError(resultado.stderr or 'pg_dump falló')
    return resultado.stdout


HEADER = """-- FRECANVAL — Base PostgreSQL completa (esquema actual + datos)
-- ============================================================
-- Incluye los esquemas negocio (catálogo, cotizaciones, usuarios)
-- y sistema (Django: migraciones, permisos, sesiones).
--
-- pgAdmin:
--   1) Conéctate a la base "postgres" → Query Tool → ejecuta:
--        CREATE DATABASE frecanval_db WITH ENCODING 'UTF8';
--   2) Conéctate a "frecanval_db" → Query Tool → abre este archivo → F5.
--   3) En la misma conexión a frecanval_db ejecuta (si no quedó aplicado):
--        ALTER DATABASE frecanval_db SET search_path TO negocio, sistema, public;
--      Cierra la conexión y vuelve a entrar para que tome efecto.
--
-- psql:
--   psql -U postgres -d postgres -c "CREATE DATABASE frecanval_db ENCODING 'UTF8';"
--   psql -U postgres -d frecanval_db -f frecanval_db.sql
--
-- En el proyecto Django:
--   - Copia .env.example a .env y pon la contraseña de TU PostgreSQL.
--   - pip install -r requirements.txt
--   - python manage.py runserver
--   No hace falta migrate si cargaste este SQL.
--
-- Usuarios incluidos (mismas claves que en este proyecto):
--   admin, DanielaDuran, HernanEsparza, PabloPachama

SET client_encoding = 'UTF8';
SET search_path TO negocio, sistema, public;

"""

FOOTER = """
ALTER DATABASE frecanval_db SET search_path TO negocio, sistema, public;
"""


def main():
    cuerpo = volcar()
    texto = HEADER + cuerpo + FOOTER
    OUT_SCRIPTS.parent.mkdir(parents=True, exist_ok=True)
    for destino in (OUT_RAIZ, OUT_SCRIPTS):
        destino.write_text(texto, encoding='utf-8')
        print(f'Generado: {destino} ({destino.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
