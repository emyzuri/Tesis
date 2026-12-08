from django.utils import timezone

from autenticacion.models import HistorialRol, Rol


def codigo_rol(user):
    if not getattr(user, 'is_authenticated', False):
        return ''
    rol = getattr(user, 'rol', None)
    if rol is None:
        return ''
    return getattr(rol, 'codigo', '') or ''


def cerrar_rol(usuario):
    HistorialRol.objects.filter(usuario=usuario, fecha_baja__isnull=True).update(
        fecha_baja=timezone.now(),
    )


def abrir_rol(usuario, rol):
    if isinstance(rol, str):
        rol = Rol.objects.get(codigo=rol)
    cerrar_rol(usuario)
    return HistorialRol.objects.create(
        usuario=usuario,
        rol=rol,
        fecha_activacion=timezone.now(),
    )
