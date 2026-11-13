# FRECANVAL - Crear el administrador inicial de una base vacía
# Ejecutar DESPUÉS de 01_crear_tablas_local.ps1 (migrate)
#
# Uso:
#   .\scripts\02_poblar_base_local.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Python = ".\venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "ERROR: Ejecuta primero .\scripts\01_crear_tablas_local.ps1" -ForegroundColor Red
    exit 1
}

Write-Host "Creando administrador; ingresa una contraseña segura cuando se solicite..."
& $Python manage.py createsuperuser
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Administrador creado. La base queda sin datos de clientes ni catálogo." -ForegroundColor Green
Write-Host "Iniciar app: .\venv\Scripts\python.exe manage.py runserver" -ForegroundColor Cyan
