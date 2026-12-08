# FRECANVAL - Poblar base local con datos de demo
# Ejecutar DESPUÉS de 01_crear_tablas_local.ps1 (migrate)
#
# Uso:
#   .\scripts\02_poblar_base_local.ps1
#   .\scripts\02_poblar_base_local.ps1 -Modo fixture    (recomendado: igual al equipo principal)
#   .\scripts\02_poblar_base_local.ps1 -Modo comandos  (regenera catálogo desde Excel vía poblar_bd)

param(
    [ValidateSet("fixture", "comandos")]
    [string]$Modo = "fixture"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Python = ".\venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "ERROR: Ejecuta primero .\scripts\01_crear_tablas_local.ps1" -ForegroundColor Red
    exit 1
}

if ($Modo -eq "fixture") {
    if (-not (Test-Path "fixtures\frecanval_datos.json")) {
        Write-Host "ERROR: No está fixtures/frecanval_datos.json" -ForegroundColor Red
        exit 1
    }
    Write-Host "Cargando datos desde fixtures/frecanval_datos.json..."
    & $Python manage.py loaddata fixtures/frecanval_datos.json
    Write-Host "Actualizando contraseñas demo (admin, ventas1-3)..."
    & $Python manage.py crear_usuarios_frecanval
} else {
    Write-Host "Creando usuarios demo..."
    & $Python manage.py crear_usuarios_frecanval
    Write-Host "Poblando catálogo (poblar_bd)..."
    & $Python manage.py poblar_bd
    Write-Host "Creando cotizaciones demo (cargar_demo_frecanval)..."
    & $Python manage.py cargar_demo_frecanval
}

Write-Host ""
Write-Host "Poblado completado." -ForegroundColor Green
Write-Host "Iniciar app: .\venv\Scripts\python.exe manage.py runserver" -ForegroundColor Cyan
Write-Host "Login: admin / Admin123*  |  ventas1 / ventas1" -ForegroundColor Cyan
