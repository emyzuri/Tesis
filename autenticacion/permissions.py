from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin

from autenticacion.roles import codigo_rol


def _rol_en(user, roles):
    return bool(user.is_authenticated and (user.is_superuser or codigo_rol(user) in roles))


class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return _rol_en(self.request.user, ('ADMINISTRADOR',))


class JefeVentasRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return _rol_en(self.request.user, ('VENDEDOR', 'ADMINISTRADOR'))


class AsesorRequiredMixin(UserPassesTestMixin):
    """Vendedor y administrador pueden operar cotizaciones."""

    def test_func(self):
        return _rol_en(self.request.user, ('VENDEDOR', 'ADMINISTRADOR'))


class CatalogoWriteRequiredMixin(UserPassesTestMixin):
    """Cualquier perfil del sistema puede gestionar el catálogo."""

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return codigo_rol(user) in ('VENDEDOR', 'ADMINISTRADOR')


class AvisoFormularioMixin:
    """Muestra un pop-up cuando el formulario no se puede guardar."""

    mensaje_formulario_invalido = 'No se guardó. Revisa los campos marcados.'

    def form_invalid(self, form):
        messages.error(self.request, self.mensaje_formulario_invalido)
        return super().form_invalid(form)
