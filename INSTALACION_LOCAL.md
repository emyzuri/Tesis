# Base local solo con PostgreSQL

Usa **un archivo SQL** (sin scripts PowerShell):

`scripts/sql/frecanval_postgres_todo_en_uno.sql`

Instrucciones cortas: `scripts/sql/LEEME.txt`

## Cifrado de datos de clientes

Antes de ejecutar las migraciones o guardar RUC y teléfonos, configura una clave
Fernet secreta y persistente en `FERNET_KEY`. Genérala una sola vez con:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Guarda el resultado en `.env` como `FERNET_KEY=<clave>` (o como variable de
entorno en Railway). No la subas al repositorio ni la cambies: sin esa clave no
se podrán descifrar los datos cifrados. Las migraciones cifran los RUC de
clientes y los teléfonos existentes en clientes y cotizaciones. El RUC de
clientes conserva la búsqueda exacta mediante una huella con clave; esa huella
no permite recuperar el valor original.

No uses una clave publicada como ejemplo: genera una clave distinta para cada
entorno y guarda una copia segura antes de migrar. Si una migración falla, no
borres manualmente filas de `django_migrations`; en PostgreSQL Django aplica
estas migraciones dentro de una transacción, por lo que un error normalmente
revierte también los cambios parciales. Revisa el estado con:

```bash
python manage.py showmigrations cotizaciones
```

Consulta el error concreto antes de reparar cualquier estado de la base de
datos.

Los volcados de la base local pueden incluir datos personales o de clientes.
No los subas al repositorio; el SQL generado se excluye de Git.
