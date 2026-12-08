from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import DetalleCotizacion
from .totales import aplicar_totales_cotizacion


def _recalcular(detalle):
    cotizacion_id = getattr(detalle, 'cotizacion_id', None)
    if not cotizacion_id:
        return
    cotizacion = getattr(detalle, 'cotizacion', None)
    if cotizacion is None or cotizacion.pk != cotizacion_id:
        from .models import Cotizacion
        cotizacion = Cotizacion.objects.filter(pk=cotizacion_id).first()
    aplicar_totales_cotizacion(cotizacion)


@receiver(post_save, sender=DetalleCotizacion)
def recalcular_al_guardar_detalle(sender, instance, **kwargs):
    if kwargs.get('raw'):
        return
    _recalcular(instance)


@receiver(post_delete, sender=DetalleCotizacion)
def recalcular_al_eliminar_detalle(sender, instance, **kwargs):
    _recalcular(instance)
