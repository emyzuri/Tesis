from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from autenticacion.identidad import resolver_usuario


class IdentidadBackend(ModelBackend):
    """Permite entrar con el usuario técnico o con el nombre y apellido."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        if password is None:
            return None
        usuario = resolver_usuario(username or kwargs.get(User.USERNAME_FIELD))
        if usuario is not None and usuario.check_password(password) and self.user_can_authenticate(usuario):
            return usuario
        User().set_password(password)
        return None
