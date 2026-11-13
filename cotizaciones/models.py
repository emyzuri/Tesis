from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from catalogos.models import Item
from .fields import EncryptedCharField
from .utils import huella_ruc

IVA_PORCENTAJE = Decimal('0.15')
MARGEN_DEFAULT = Decimal('0.62')
NUMERO_INICIAL_ANIO = 500


def cotizaciones_pdf_por_anio(instance, filename):
    """Guarda PDFs en media/<año>/sin subcarpetas extra."""
    year = timezone.now().year
    if instance and instance.fecha_creacion:
        year = instance.fecha_creacion.year
    # Solo el nombre del archivo dentro de la carpeta del año
    name = filename.replace('\\', '/').split('/')[-1]
    return f'{year}/{name}'


class Cliente(models.Model):
    razon_social = models.CharField(max_length=150)
    ruc = EncryptedCharField(max_length=255, blank=True)
    ruc_fingerprint = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
        editable=False,
    )
    direccion = models.CharField(max_length=255, blank=True)
    ciudad = models.CharField(max_length=100, blank=True)
    telefono = EncryptedCharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    contacto = models.CharField(max_length=150, blank=True)
    cargo = models.CharField(max_length=100, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['razon_social']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        if update_fields is None or 'ruc' in update_fields:
            self.ruc_fingerprint = huella_ruc(self.ruc)
            if update_fields is not None:
                kwargs['update_fields'] = {*update_fields, 'ruc_fingerprint'}
        super().save(*args, **kwargs)

    def __str__(self):
        if self.ruc:
            return f'{self.razon_social} ({self.ruc})'
        return self.razon_social


class Cotizacion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente'
        APROBADA = 'APROBADA', 'Aprobada'
        RECHAZADA = 'RECHAZADA', 'Rechazada'
        ADJUDICADA = 'ADJUDICADA', 'Adjudicada'

    numero_cotizacion = models.CharField(max_length=30, blank=True, db_index=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    asesor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='cotizaciones',
    )

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cotizaciones',
    )

    # Datos de la oferta
    descripcion_proceso = models.CharField(
        max_length=255,
        blank=True,
        help_text='Proceso asociado (referencia / descripción breve)',
        verbose_name='Proceso asociado',
    )
    numero_contrato = models.CharField(max_length=100, blank=True)  # legado; no se usa en formularios
    tipo = models.CharField(max_length=100, blank=True)  # legado; no se usa en formularios
    presupuesto = models.CharField(max_length=100, blank=True)
    preventa_responsable = models.CharField(max_length=120, blank=True)
    linea_negocio = models.CharField(max_length=120, blank=True)
    marca = models.CharField(max_length=120, blank=True)
    tipo_proyecto = models.CharField(max_length=120, blank=True)
    costo_importacion = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    costo_nacionalizacion = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )

    # Datos cliente (snapshot al momento de cotizar)
    cliente_nombre = models.CharField(max_length=150)
    cliente_ruc = models.CharField(max_length=20, blank=True)
    cliente_direccion = models.CharField(max_length=255, blank=True)
    cliente_ciudad = models.CharField(max_length=100, blank=True)
    cliente_telefono = EncryptedCharField(max_length=255, blank=True)
    cliente_email = models.EmailField(blank=True)
    cliente_contacto = models.CharField(max_length=150, blank=True)
    cliente_cargo = models.CharField(max_length=100, blank=True)

    # Condiciones de la oferta
    forma_facturacion = models.CharField(max_length=150, blank=True)
    tiempo_entrega = models.CharField(max_length=100, blank=True, default='90 dias laborables')
    forma_pago = models.CharField(
        max_length=150,
        blank=True,
        default='40% anticipo 60% saldo contra entrega',
    )
    garantia = models.CharField(max_length=100, blank=True, default='3 Años')
    validez_oferta = models.CharField(max_length=50, blank=True, default='30 Días')
    nota = models.TextField(
        blank=True,
        default=(
            'La oferta incluye únicamente lo detallado en la misma, '
            'de requerirse trabajos adicionales, estos se facturarán por separado.'
        ),
    )

    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
        db_index=True,
    )
    adjudicado_a = models.CharField(
        max_length=150,
        blank=True,
        help_text='Persona o área a quien se adjudica la venta',
    )
    fecha_adjudicacion = models.DateTimeField(null=True, blank=True)
    archivo_pdf = models.FileField(
        upload_to=cotizaciones_pdf_por_anio,
        blank=True,
        null=True,
    )

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Cotización'
        verbose_name_plural = 'Cotizaciones'

    def __str__(self):
        numero = self.numero_cotizacion or f'#{self.id}'
        return f'Cotización {numero} - {self.estado}'

    @staticmethod
    def generar_numero():
        year = timezone.now().year
        prefijo = f'Q-{year}-'
        existentes = (
            Cotizacion.objects.filter(numero_cotizacion__startswith=prefijo)
            .values_list('numero_cotizacion', flat=True)
        )
        max_seq = NUMERO_INICIAL_ANIO - 1
        for numero in existentes:
            try:
                seq = int(str(numero).split('-')[-1])
                if seq > max_seq:
                    max_seq = seq
            except (TypeError, ValueError):
                continue
        return f'{prefijo}{max_seq + 1}'

    def save(self, *args, **kwargs):
        creating = self.pk is None
        super().save(*args, **kwargs)
        if creating and not self.numero_cotizacion:
            self.numero_cotizacion = self.generar_numero()
            super().save(update_fields=['numero_cotizacion'])

    @property
    def esta_adjudicada(self):
        return self.estado == self.Estado.ADJUDICADA

    @property
    def subtotal(self):
        total = self.detalles.aggregate(total=models.Sum('subtotal'))['total']
        return total or Decimal('0.00')

    @property
    def iva(self):
        return (self.subtotal * IVA_PORCENTAJE).quantize(Decimal('0.01'))

    @property
    def total(self):
        return (self.subtotal + self.iva).quantize(Decimal('0.01'))


class DetalleCotizacion(models.Model):
    cotizacion = models.ForeignKey(
        Cotizacion,
        on_delete=models.CASCADE,
        related_name='detalles',
    )
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    orden = models.PositiveIntegerField(default=1)
    descripcion = models.CharField(max_length=255, blank=True)
    modelo = models.CharField(max_length=100, blank=True)
    unidad = models.CharField(max_length=20, default='u.')
    cantidad = models.IntegerField()

    preventa_responsable = models.CharField(max_length=120, blank=True)
    linea_negocio = models.CharField(max_length=120, blank=True)
    marca = models.CharField(max_length=120, blank=True)
    tipo_proyecto = models.CharField(max_length=120, blank=True)
    proveedor_nombre = models.CharField(max_length=150, blank=True)

    precio_lista = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    mano_obra = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    movilizacion = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    materiales_instalacion = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    otros = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    margen = models.DecimalField(max_digits=5, decimal_places=2, default=MARGEN_DEFAULT)

    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['orden', 'id']
        verbose_name = 'Ítem de cotización'
        verbose_name_plural = 'Ítems de cotización'

    def __str__(self):
        return f'Detalle #{self.id} - Cotización #{self.cotizacion_id}'

    @property
    def costo_unitario(self):
        return (
            self.precio_lista
            + self.mano_obra
            + self.movilizacion
            + self.materiales_instalacion
            + self.otros
        )

    @property
    def margen_porcentaje(self):
        return (self.margen * Decimal('100')).quantize(Decimal('0.01'))

    @property
    def precio_lista_total(self):
        return (self.precio_lista * self.cantidad).quantize(Decimal('0.01'))

    def recalcular(self):
        costo = self.costo_unitario
        self.precio_unitario = (costo * (Decimal('1') + self.margen)).quantize(Decimal('0.01'))
        self.subtotal = (self.precio_unitario * self.cantidad).quantize(Decimal('0.01'))
