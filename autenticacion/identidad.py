import unicodedata

from django.contrib.auth import get_user_model


def _plano(texto):
    plano = unicodedata.normalize('NFD', (texto or '').casefold())
    return ''.join(c for c in plano if unicodedata.category(c) != 'Mn')


def compactar_identidad(texto):
    return ''.join(_plano(texto).split())


def resolver_usuario(identidad):
    """Acepta el username o el nombre y apellido, con o sin tildes y espacios."""
    User = get_user_model()
    crudo = (identidad or '').strip()
    if not crudo:
        return None
    exacto = User.objects.filter(username__iexact=crudo).first()
    if exacto is not None:
        return exacto
    clave = compactar_identidad(crudo)
    if len(clave) < 4:
        return None
    candidatos = []
    for usuario in User.objects.only('id', 'username', 'first_name', 'last_name'):
        nombre = compactar_identidad(f'{usuario.first_name} {usuario.last_name}')
        usuario_compacto = compactar_identidad(usuario.username)
        if clave in {nombre, usuario_compacto} and clave:
            candidatos.append(usuario)
    if len(candidatos) == 1:
        return candidatos[0]
    return None
