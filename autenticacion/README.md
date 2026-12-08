# Módulo 1 · Autenticación

Usuarios del sistema, inicio y cierre de sesión, pantalla de inicio y dashboard.

- El modelo de usuario está en `models.py`. Django lo usa como `AUTH_USER_MODEL`.
- Los permisos por rol están en `permissions.py`.
- Inicio, dashboard y el alta de usuarios de demostración viven en `views.py` y en `management/`.
- La pantalla de login está en `templates/autenticacion/`.

Las rutas `/`, `/dashboard/`, `/login/` y `/logout/` se declaran en `core/urls.py` y llaman a este módulo.
