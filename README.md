# FRECANVAL

Sistema web para armar cotizaciones de FRECANVAL Cía. Ltda. Es un solo proyecto Django. PostgreSQL guarda los datos. Las pantallas usan Bootstrap.

El explorador ordena las carpetas por nombre y no les asigna color. Los cinco módulos conservan el nombre con el que Python los importa. Cada uno tiene su `README.md` con el número de módulo. El material que no ejecuta la aplicación va al final, con prefijo `z90` y `z91`.

## Módulos

| N.º | Carpeta | Para qué sirve |
| --- | --- | --- |
| 1 | `autenticacion` | Usuarios, inicio de sesión, pantalla de inicio y dashboard |
| 2 | `catalogos` | Categorías, proveedores, ítems, cuadrillas y listas |
| 3 | `cotizaciones` | Clientes, cotizaciones, cálculo, PDF y repositorio de PDFs |
| 4 | `asistente` | Consulta en lenguaje natural con el modelo de OpenAI |
| 5 | `core` | Arranque del proyecto, rutas generales y validaciones compartidas |

Esas cinco carpetas no llevan número en el nombre. Django las carga por ese nombre (`INSTALLED_APPS`, migraciones e imports). Renombrarlas deja la aplicación sin poder arrancar.

## Carpetas que también usa la aplicación

| Carpeta | Para qué sirve |
| --- | --- |
| `templates` | Páginas HTML. Hay una subcarpeta por módulo, más `base.html`, `home.html` y `dashboard.html` |
| `static` | Imágenes y archivos fijos que sirven las pantallas |
| `fixtures` | Copia de datos de demostración para cargar la base después de migrar |
| `scripts` | Instalación local, SQL de PostgreSQL y generador del manual técnico |

En la raíz están `manage.py`, `requirements.txt`, `runtime.txt`, `Procfile` y `railway.toml`. Esos archivos arrancan el proyecto en la computadora y en Railway.

## Material fuera del código

| Carpeta | Para qué sirve |
| --- | --- |
| `z90_documentos` | Manual técnico del sistema y los textos usados para los prototipos |
| `z91_prototipos` | Imágenes de las pantallas de diseño. Siguen en esta carpeta. Git no sube los PNG |

La carpeta `documentos tesis` guarda textos de la tesis y el manual de referencia de otro trabajo. No forma parte del programa. Git no la sube y el editor la oculta.

También quedan en disco, ocultas en el explorador y fuera de Git: `venv` (entorno de Python), `media` (PDF generados), `staticfiles` (archivos estáticos reunidos para producción) y `_extract_docs` (notas temporales).
