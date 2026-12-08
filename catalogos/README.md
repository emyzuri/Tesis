# Módulo 2 · Catálogos

Datos que se registran antes de armar una cotización.

- Categorías y proveedores. El nombre no se repite aunque cambie mayúsculas y minúsculas.
- Ítems, con proveedor obligatorio y costo que no puede ser negativo.
- Cuadrillas.
- Listas de opciones (preventa, línea, marca, tipo de proyecto). Esas listas no tienen llave foránea: la cotización copia el texto elegido.

Ciudad y teléfono se validan con las reglas de `core/validaciones.py`. La ciudad, cuando se llena, tiene que ser de Ecuador. El teléfono es opcional y, si se escribe, solo acepta dígitos.

Pantallas en `templates/catalogos/`. Rutas bajo `/catalogos/`.
