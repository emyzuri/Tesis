"""
Genera scripts/sql/frecanval_postgres_todo_en_uno.sql (esquema + datos).
Ejecutar en la PC que ya tiene la base poblada: python scripts/generar_sql_postgres.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

import django

django.setup()

from django.apps import apps
from django.core.management import call_command
from django.db import connection

OUT = ROOT / 'scripts' / 'sql' / 'frecanval_postgres_todo_en_uno.sql'
PYTHON = ROOT / 'venv' / 'Scripts' / 'python.exe'
if not PYTHON.exists():
    PYTHON = Path(sys.executable)

MIGRATIONS = [
    ('contenttypes', '0001_initial'),
    ('contenttypes', '0002_remove_content_type_name'),
    ('auth', '0001_initial'),
    ('auth', '0002_alter_permission_name_max_length'),
    ('auth', '0003_alter_user_email_max_length'),
    ('auth', '0004_alter_user_username_opts'),
    ('auth', '0005_alter_user_last_login_null'),
    ('auth', '0006_require_contenttypes_0002'),
    ('auth', '0007_alter_validators_add_error_messages'),
    ('auth', '0008_alter_user_username_max_length'),
    ('auth', '0009_alter_user_last_name_max_length'),
    ('auth', '0010_alter_group_name_max_length'),
    ('auth', '0011_update_proxy_permissions'),
    ('auth', '0012_alter_user_first_name_max_length'),
    ('autenticacion', '0001_initial'),
    ('admin', '0001_initial'),
    ('admin', '0002_logentry_remove_auto_add'),
    ('admin', '0003_logentry_add_action_flag_choices'),
    ('autenticacion', '0002_alter_usuario_rol'),
    ('autenticacion', '0003_alter_usuario_rol'),
    ('catalogos', '0001_initial'),
    ('catalogos', '0002_item_modelo_item_unidad_proveedor_ciudad_and_more'),
    ('catalogos', '0003_cuadrilla_alter_categoria_options_alter_item_options_and_more'),
    ('catalogos', '0004_item_categoria_related_name'),
    ('catalogos', '0005_categoria_uq_categoria_nombre_normalizado_and_more'),
    ('cotizaciones', '0001_initial'),
    ('cotizaciones', '0002_cotizacion_cliente_cargo_cotizacion_cliente_ciudad_and_more'),
    ('cotizaciones', '0003_alter_detallecotizacion_options_and_more'),
    ('cotizaciones', '0004_frecanval_clientes_estados_pdf'),
    ('cotizaciones', '0005_pdf_por_anio'),
    ('cotizaciones', '0006_cifrar_telefonos'),
    ('cotizaciones', '0007_cifrar_ruc_cliente'),
    ('catalogos', '0006_drop_legacy_unprefixed_tables'),
    ('sessions', '0001_initial'),
]


def sql_literal(val):
    if val is None:
        return 'NULL'
    if isinstance(val, bool):
        return 'TRUE' if val else 'FALSE'
    if isinstance(val, (int, float)):
        return str(val)
    s = str(val).replace("'", "''")
    return f"'{s}'"


def collect_schema():
    parts = []
    for app, name in MIGRATIONS:
        r = subprocess.run(
            [str(PYTHON), 'manage.py', 'sqlmigrate', app, name],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        if r.returncode != 0:
            raise RuntimeError(f'sqlmigrate {app} {name}: {r.stderr}')
        parts.append(f'-- migrate {app}.{name}\n{r.stdout}\n')
    return '\n'.join(parts)


def table_insert_sql(table, columns, rows):
    if not rows:
        return ''
    col_list = ', '.join(f'"{c}"' for c in columns)
    lines = [f'INSERT INTO "{table}" ({col_list}) VALUES']
    value_rows = []
    for row in rows:
        vals = ', '.join(sql_literal(row[c]) for c in columns)
        value_rows.append(f'  ({vals})')
    lines.append(',\n'.join(value_rows) + ';\n')
    return '\n'.join(lines)


def collect_data():
    """Exporta tablas de negocio + django_migrations desde la BD conectada."""
    skip_prefix = ('django_', 'auth_')
    business_first = [
        'autenticacion_usuario',
        'catalogos_proveedor',
        'catalogos_categoria',
        'catalogos_opcionlista',
        'catalogos_cuadrilla',
        'catalogos_item',
        'cotizaciones_cliente',
        'cotizaciones_cotizacion',
        'cotizaciones_detallecotizacion',
        'autenticacion_usuario_groups',
        'autenticacion_usuario_user_permissions',
    ]
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT tablename FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY tablename
            """
        )
        all_tables = [r[0] for r in cur.fetchall()]

    ordered = [t for t in business_first if t in all_tables]
    for t in all_tables:
        if t not in ordered and not t.startswith(skip_prefix):
            ordered.append(t)
    for t in all_tables:
        if t.startswith('django_') or t.startswith('auth_'):
            if t not in ordered:
                ordered.append(t)

    chunks = ['-- Datos\n']
    with connection.cursor() as cur:
        for table in ordered:
            cur.execute(
                """
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %s
                ORDER BY ordinal_position
                """,
                [table],
            )
            columns = [r[0] for r in cur.fetchall()]
            if not columns:
                continue
            cols_sql = ', '.join(f'"{c}"' for c in columns)
            cur.execute(f'SELECT {cols_sql} FROM "{table}"')
            rows = [dict(zip(columns, r)) for r in cur.fetchall()]
            if rows:
                chunks.append(f'-- {table} ({len(rows)} filas)\n')
                chunks.append(table_insert_sql(table, columns, rows))
    return ''.join(chunks)


def main():
    header = """-- FRECANVAL — Base PostgreSQL completa (tablas + datos)
-- =====================================================
-- pgAdmin (recomendado):
--   1) Conéctate a la base "postgres" → Query Tool → ejecuta SOLO el bloque "CREAR BASE".
--   2) Conéctate a "frecanval_db" → Query Tool → ejecuta TODO lo demás (desde ESQUEMA).
--
-- psql (una sola línea crear base, luego restaurar):
--   psql -U postgres -d postgres -c "CREATE DATABASE frecanval_db ENCODING 'UTF8';"
--   psql -U postgres -d frecanval_db -f scripts/sql/frecanval_postgres_todo_en_uno.sql
--   (saltando las líneas de CREAR BASE si la base ya existe)

-- ========== CREAR BASE (ejecutar conectado a "postgres") ==========
-- CREATE DATABASE frecanval_db WITH ENCODING 'UTF8';
-- Si ya existe, omite lo anterior y conéctate a frecanval_db.

-- ========== ESQUEMA + DATOS (ejecutar conectado a "frecanval_db") ==========
BEGIN;
SET client_encoding = 'UTF8';

"""
    schema = collect_schema()
    data = collect_data()
    footer = """
COMMIT;

-- Crea el administrador de la aplicación con:
-- python manage.py createsuperuser
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(header + schema + data + footer, encoding='utf-8')
    print(f'Generado: {OUT} ({OUT.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
