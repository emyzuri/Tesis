from django.contrib.auth.mixins import UserPassesTestMixin


def _rol_en(user, roles):
    return bool(user.is_authenticated and (user.is_superuser or getattr(user, 'rol', '') in roles))


class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return _rol_en(self.request.user, ('ADMINISTRADOR',))


class JefeVentasRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return _rol_en(self.request.user, ('JEFE_VENTAS', 'ADMINISTRADOR'))


class AsesorRequiredMixin(UserPassesTestMixin):
    """Asesor / Ventas / Jefe / Admin pueden operar."""

    def test_func(self):
        return _rol_en(self.request.user, ('ASESOR', 'ADMINISTRADOR', 'JEFE_VENTAS'))


class CatalogoWriteRequiredMixin(UserPassesTestMixin):
    """Cualquier perfil del sistema (Admin, Ventas líder, Ventas) puede gestionar catálogo."""

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        rol = getattr(user, 'rol', '')
        return rol in ('ASESOR', 'ADMINISTRADOR', 'JEFE_VENTAS') or bool(rol)