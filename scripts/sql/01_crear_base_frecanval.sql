-- FRECANVAL - Crear base de datos local (PostgreSQL)
-- Ejecutar conectado a la base "postgres" (no dentro de frecanval_db).
--
-- Opción A - psql (Windows, ajusta usuario si no es postgres):
--   psql -U postgres -d postgres -f scripts/sql/01_crear_base_frecanval.sql
--
-- Opción B - pgAdmin: Query Tool sobre la base "postgres" y ejecutar este archivo.

-- Si ya existe, no hace nada (evita error al repetir).
SELECT 'CREATE DATABASE frecanval_db ENCODING ''UTF8'''
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'frecanval_db')\gexec

-- Opcional: usuario dedicado (descomenta y cambia la contraseña si lo usas)
-- CREATE USER frecanval_user WITH PASSWORD 'cambia_esta_clave';
-- GRANT ALL PRIVILEGES ON DATABASE frecanval_db TO frecanval_user;
