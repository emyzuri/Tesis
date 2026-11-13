# FRECANVAL - Crear tablas (migraciones Django) en PostgreSQL local
# Requisitos: Python 3.12+, PostgreSQL, base frecanval_db creada, archivo .env configurado
#
# Uso (PowerShell, desde la raíz del proyecto):
#   .\scripts\01_crear_tablas_local.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if (-not (Test-Path ".env")) {
    Write-Host "ERROR: No existe .env. Copia .env.example a .env y pon DB_PASSWORD de PostgreSQL." -ForegroundColor Red
    exit 1
}

if (-not (Test-Path ".\venv\Scripts\python.exe")) {
    Write-Host "Creando entorno virtual..."
    python -m venv venv
}

Write-Host "Instalando dependencias..."
.\venv\Scripts\python.exe -m pip install -q -r requirements.txt

Write-Host "Aplicando migraciones (crea todas las tablas)..."
.\venv\Scripts\python.exe manage.py migrate

Write-Host ""
Write-Host "Listo. Tablas creadas. Ahora ejecuta:" -ForegroundColor Green
Write-Host "  .\scripts\02_poblar_base_local.ps1" -ForegroundColor Green
