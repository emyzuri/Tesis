Datos exportados desde PostgreSQL (catálogo, clientes, cotizaciones demo).

Instalación completa en otra PC: ver scripts/INSTALACION_LOCAL.md

Cargar manualmente (después de migrate):

  python manage.py crear_usuarios_frecanval
  python manage.py loaddata fixtures/frecanval_datos.json

O en PowerShell: .\scripts\02_poblar_base_local.ps1
