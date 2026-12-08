from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from catalogos.models import Cuadrilla, Item

IVA_PORCENTAJE = Decimal('0.15')
MARGEN_DEFAULT = Decimal('0.62')
NUMERO_INICIAL_ANIO = 500
CANTIDAD_MAXIMA = 1000


def cotizaciones_pdf_por_anio(instance, filename):
    """Guarda PDFs en media/<año>/sin subcarpetas extra."""
    year = timezone.now().year
    if instance and instance.fecha_creacion:
        year = instance.fecha_creacion.year
    # Solo el nombre del archivo dentro de la carpeta del año
    name = filename.replace('\\', '/').split('/')[-1]
    return f'{year}/{name}'


class Cliente(models.Model):
    class EstadoCliente(models.TextChoices):
        ACTIVO = 'ACTIVO', 'Activo'
        INACTIVO = 'INACTIVO', 'Inactivo'

    razon_social = models.CharField(max_length=150)
    ruc = models.CharField(max_length=40)
    direccion = models.CharField(max_length=255, blank=True)
    pais = models.ForeignKey(
        'catalogos.Pais',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        db_column='id_pais',
        related_name='clientes',
        verbose_name='País',
    )
    ciudad = models.ForeignKey(
        'catalogos.Ciudad',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='id_ciudad',
        related_name='clientes',
    )
    telefono = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    estado_cliente = models.CharField(
        max_length=20,
        choices=EstadoCliente.choices,
        default=EstadoCliente.ACTIVO,
        db_index=True,
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['razon_social']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
        constraints = [
            models.CheckConstraint(
                condition=Q(ruc__regex=r'^.{4,40}$'),
                name='cliente_identificacion_fiscal',
            ),
            models.UniqueConstraint(fields=['ruc'], name='clientes_ruc_unico'),
            models.CheckConstraint(
                condition=Q(estado_cliente__in=['ACTIVO', 'INACTIVO']),
                name='cliente_estado_valido',
            ),
        ]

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

    numero_cotizacion = models.CharField(max_length=30, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)
    asesor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='cotizaciones',
    )

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name='cotizaciones',
    )

    # Datos de la oferta
    descripcion_proceso = models.CharField(
        max_length=255,
        blank=True,
        help_text='Proceso asociado (referencia / descripción breve)',
        verbose_name='Proceso asociado',
    )
    numero_contrato = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Número de contrato',
        help_text='Solo cuando la cotización es del sector público.',
    )

    # Condiciones de la oferta
    tiempo_entrega = models.CharField(max_length=100, blank=True, default='90 dias laborables')
    garantia = models.CharField(max_length=100, blank=True, default='3 Años')
    validez_oferta = models.CharField(max_length=50, blank=True, default='30 Días')
    nota = models.TextField(
        blank=True,
        default=(
            'La oferta incluye únicamente lo detallado en la misma, '
            'de requerirse trabajos adicionales, estos se facturarán por separado.'
        ),
    )
    observaciones = models.TextField(
        blank=True,
        null=True,
        help_text='Motivo de rechazo, anulación o notas de entrega.',
    )

    estado_cotizacion = models.CharField(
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
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    iva = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Cotización'
        verbose_name_plural = 'Cotizaciones'
        constraints = [
            models.UniqueConstraint(
                fields=['numero_cotizacion'],
                condition=~Q(numero_cotizacion=''),
                name='cotizacion_numero_unico',
            ),
            models.CheckConstraint(
                condition=Q(estado_cotizacion__in=[
                    'PENDIENTE', 'APROBADA', 'RECHAZADA', 'ADJUDICADA',
                ]),
                name='cotizacion_estado_valido',
            ),
            models.CheckConstraint(
                condition=(
                    Q(adjudicado_a='', fecha_adjudicacion__isnull=True)
                    | (~Q(adjudicado_a='') & Q(fecha_adjudicacion__isnull=False))
                ),
                name='cotizacion_adjudicacion_coherente',
            ),
        ]

    def __str__(self):
        numero = self.numero_cotizacion or f'#{self.id}'
        return f'Cotización {numero} - {self.estado_cotizacion}'

    @property
    def cliente_nombre(self):
        return self.cliente.razon_social if self.cliente_id else ''

    @property
    def cliente_ruc(self):
        return self.cliente.ruc if self.cliente_id else ''

    @property
    def cliente_direccion(self):
        return self.cliente.direccion if self.cliente_id else ''

    @property
    def cliente_ciudad(self):
        if self.cliente_id and self.cliente.ciudad_id:
            return self.cliente.ciudad.nombre_ciudad
        return ''

    @property
    def cliente_telefono(self):
        return self.cliente.telefono if self.cliente_id else ''

    @property
    def cliente_email(self):
        return self.cliente.email if self.cliente_id else ''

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
        return self.estado_cotizacion == self.Estado.ADJUDICADA


class DetalleCotizacion(models.Model):
    cotizacion = models.ForeignKey(
        Cotizacion,
        on_delete=models.CASCADE,
        related_name='detalles',
    )
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    cuadrilla = models.ForeignKey(
        Cuadrilla,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detalles',
    )
    orden = models.PositiveIntegerField(default=1)
    cantidad = models.IntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(CANTIDAD_MAXIMA, message='La cantidad máxima por ítem es 1.000.'),
        ],
    )

    precio_lista = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(0)],
    )
    mano_obra = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(0)],
    )
    movilizacion = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(0)],
    )
    materiales_instalacion = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(0)],
    )
    otros = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(0)],
    )
    margen = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=MARGEN_DEFAULT,
        validators=[MinValueValidator(0)],
    )

    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )

    class Meta:
        ordering = ['orden', 'id']
        verbose_name = 'Ítem de cotización'
        verbose_name_plural = 'Ítems de cotización'
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gte=1), name='detalle_cantidad_minima'),
            models.CheckConstraint(condition=Q(cantidad__lte=CANTIDAD_MAXIMA), name='detalle_cantidad_maxima'),
            models.CheckConstraint(condition=Q(precio_lista__gte=0), name='detalle_precio_lista'),
            models.CheckConstraint(condition=Q(mano_obra__gte=0), name='detalle_mano_obra'),
            models.CheckConstraint(condition=Q(movilizacion__gte=0), name='detalle_movilizacion'),
            models.CheckConstraint(
                condition=Q(materiales_instalacion__gte=0),
                name='detalle_materiales',
            ),
            models.CheckConstraint(condition=Q(otros__gte=0), name='detalle_otros'),
            models.CheckConstraint(condition=Q(margen__gte=0), name='detalle_margen'),
            models.UniqueConstraint(fields=['cotizacion', 'orden'], name='detalle_orden_unico'),
        ]

    def __str__(self):
        return f'Detalle #{self.id} - Cotización #{self.cotizacion_id}'

    @property
    def descripcion(self):
        item = self.item
        if not item:
            return ''
        modelo = item.modelo_item
        nombre = (item.nombre_item or '').strip()
        if modelo and modelo.lower() not in nombre.lower():
            return f'{nombre} — Modelo: {modelo}'
        return nombre

    @property
    def modelo(self):
        return self.item.modelo_item if self.item_id else ''

    @property
    def unidad(self):
        return self.item.unidad_item if self.item_id else 'u.'

    @property
    def proveedor_nombre(self):
        if self.item_id and self.item.proveedor_id:
            return self.item.proveedor.nombre_proveedor
        return ''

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

    def save(self, *args, **kwargs):
        self.recalcular()
        super().save(*args, **kwargs)

    def recalcular(self):
        from decimal import InvalidOperation

        try:
            costo = self.costo_unitario
            self.precio_unitario = (costo * (Decimal('1') + self.margen)).quantize(Decimal('0.01'))
            self.subtotal = (self.precio_unitario * self.cantidad).quantize(Decimal('0.01'))
            if self.precio_unitario.copy_abs() >= Decimal('100000000'):
                raise InvalidOperation
            if self.subtotal is not None and self.subtotal.copy_abs() >= Decimal('10000000000'):
                raise InvalidOperation
        except (InvalidOperation, OverflowError, TypeError, ValueError) as exc:
            raise ValidationError({
                'cantidad': (
                    'La cantidad o el precio genera un total demasiado grande. '
                    'El máximo por ítem es 1.000 unidades.'
                ),
            }) from exc
