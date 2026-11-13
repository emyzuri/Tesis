Los volcados de base de datos no se versionan porque pueden contener cuentas,
datos personales y registros de clientes.

Para iniciar una base vacía:

  python manage.py migrate
  python manage.py createsuperuser

Después de iniciar sesión, agrega los datos de catálogo y clientes desde la
aplicación. No cargues copias de producción en un repositorio público.
