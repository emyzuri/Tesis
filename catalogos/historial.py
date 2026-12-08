from django.db.models import Exists, OuterRef
from django.utils import timezone

from catalogos.models import HistorialItem, HistorialProveedor, Item, Proveedor


def activos(modelo):
    """Registros con un historial abierto. Sin distinct, para poder unir querysets."""
    if modelo is Proveedor:
        abierto = HistorialProveedor.objects.filter(
            proveedor_id=OuterRef('pk'),
            fecha_baja__isnull=True,
        )
    elif modelo is Item:
        abierto = HistorialItem.objects.filter(
            item_id=OuterRef('pk'),
            fecha_baja__isnull=True,
        )
    else:
        return modelo.objects.none()
    return modelo.objects.filter(Exists(abierto))


def items_vigentes():
    """Ítems activos cuyo proveedor también está activo."""
    return activos(Item).filter(proveedor_id__in=activos(Proveedor).values('pk'))


def inactivos(modelo):
    return modelo.objects.exclude(pk__in=activos(modelo))


def dar_de_baja(registro):
    historial = registro.historiales.filter(fecha_baja__isnull=True).first()
    if historial is None:
        return
    historial.fecha_baja = timezone.now()
    historial.save(update_fields=['fecha_baja'])


def activar(registro):
    if registro.historiales.filter(fecha_baja__isnull=True).exists():
        return
    ahora = timezone.now()
    if isinstance(registro, Proveedor):
        HistorialProveedor.objects.create(proveedor=registro, fecha_activacion=ahora)
    elif isinstance(registro, Item):
        HistorialItem.objects.create(item=registro, fecha_activacion=ahora)


def asegurar_historial(registro):
    activar(registro)


# Compatibilidad con el nombre anterior del módulo.
asegurar_vigencia = asegurar_historial
