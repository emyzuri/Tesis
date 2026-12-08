from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower

from core.validaciones import telefono_ecuador, validar_telefono


class Pais(models.Model):
    id_pais = models.AutoField(primary_key=True)
    nombre_pais = models.CharField(max_length=100, unique=True)
    codigo_iso = models.CharField(max_length=2, unique=True)

    class Meta:
        db_table = 'pais'
        ordering = ['nombre_pais']
        verbose_name = 'País'
        verbose_name_plural = 'Países'

    def __str__(self):
        return self.nombre_pais


class Division(models.Model):
    class Tipo(models.TextChoices):
        PROVINCIA = 'PROVINCIA', 'Provincia'
        ESTADO = 'ESTADO', 'Estado'
        DEPARTAMENTO = 'DEPARTAMENTO', 'Departamento'
        REGION = 'REGION', 'Región'

    id_division = models.AutoField(primary_key=True)
    pais = models.ForeignKey(
        Pais,
        on_delete=models.PROTECT,
        db_column='id_pais',
        related_name='divisiones',
    )
    nombre_division = models.CharField(max_length=100)
    tipo_division = models.CharField(
        max_length=20,
        choices=Tipo.choices,
        default=Tipo.PROVINCIA,
    )

    class Meta:
        db_table = 'division'
        ordering = ['nombre_division']
        unique_together = [('pais', 'nombre_division')]
        verbose_name = 'División'
        verbose_name_plural = 'Divisiones'

    def __str__(self):
        return self.nombre_division


class Ciudad(models.Model):
    id_ciudad = models.AutoField(primary_key=True)
    division = models.ForeignKey(
        Division,
        on_delete=models.PROTECT,
        db_column='id_division',
        related_name='ciudades',
    )
    nombre_ciudad = models.CharField(max_length=100)

    class Meta:
        db_table = 'ciudad'
        ordering = ['nombre_ciudad']
        unique_together = [('division', 'nombre_ciudad')]
        verbose_name = 'Ciudad'
        verbose_name_plural = 'Ciudades'

    def __str__(self):
        return self.nombre_ciudad


class Marca(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        db_table = 'marca'
        ordering = ['nombre']
        verbose_name = 'Marca'
        verbose_name_plural = 'Marcas'
        constraints = [
            models.UniqueConstraint(Lower('nombre'), name='marca_nombre_unico'),
        ]

    def __str__(self):
        return self.nombre


class Modelo(models.Model):
    marca = models.ForeignKey(
        Marca,
        on_delete=models.PROTECT,
        related_name='modelos',
    )
    nombre = models.CharField(max_length=100)

    class Meta:
        db_table = 'modelo'
        ordering = ['nombre']
        verbose_name = 'Modelo'
        verbose_name_plural = 'Modelos'
        constraints = [
            models.UniqueConstraint(fields=['marca', 'nombre'], name='modelo_unico_por_marca'),
        ]

    def __str__(self):
        return f'{self.marca.nombre} · {self.nombre}'


class UnidadMedida(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=50)

    class Meta:
        db_table = 'unidad_medida'
        ordering = ['codigo']
        verbose_name = 'Unidad de medida'
        verbose_name_plural = 'Unidades de medida'

    def __str__(self):
        return self.codigo


class Proveedor(models.Model):
    nombre_proveedor = models.CharField(max_length=150)
    contacto_proveedor = models.CharField(max_length=100, blank=True)
    email_proveedor = models.EmailField(blank=True)
    identificacion_fiscal = models.CharField(
        max_length=40,
        blank=True,
        verbose_name='RUC / Tax ID',
        help_text='RUC en Ecuador (13 dígitos). EIN u otro identificador en el extranjero.',
    )
    telefono_proveedor = models.CharField(max_length=40, blank=True)
    pais = models.ForeignKey(
        Pais,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        db_column='id_pais',
        related_name='proveedores',
        verbose_name='País',
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='id_division',
        related_name='proveedores',
        verbose_name='Provincia / Estado',
    )
    ciudad = models.ForeignKey(
        Ciudad,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='id_ciudad',
        related_name='proveedores',
    )
    direccion_proveedor = models.CharField(max_length=255, blank=True)
    observaciones_proveedor = models.TextField(blank=True)

    class Calificacion(models.IntegerChoices):
        BAJA = 1, '★'
        MEDIA = 2, '★★'
        ALTA = 3, '★★★'

    calificacion = models.PositiveSmallIntegerField(
        choices=Calificacion.choices,
        default=Calificacion.MEDIA,
    )

    class Meta:
        ordering = ['nombre_proveedor']
        verbose_name_plural = 'Proveedores'
        constraints = [
            models.UniqueConstraint(Lower('nombre_proveedor'), name='proveedor_nombre_unico'),
            models.UniqueConstraint(
                Lower('identificacion_fiscal'),
                condition=~Q(identificacion_fiscal=''),
                name='proveedor_identificacion_unica',
            ),
            models.CheckConstraint(
                condition=Q(calificacion__gte=1, calificacion__lte=3),
                name='proveedor_calificacion_1_a_3',
            ),
        ]

    def __str__(self):
        return self.nombre_proveedor

    @property
    def estrellas(self):
        return '★' * self.calificacion + '☆' * (3 - self.calificacion)


class Categoria(models.Model):
    """Equivalente a Línea de Negocio en el Excel (también se usa como categoría de ítem)."""
    nombre = models.CharField(max_length=100)

    class Meta:
        ordering = ['nombre']
        verbose_name_plural = 'Categorías'
        constraints = [
            models.UniqueConstraint(Lower('nombre'), name='categoria_nombre_unico'),
        ]

    def __str__(self):
        return self.nombre


class Cuadrilla(models.Model):
    """Listado de trabajadores / cuadrillas del Excel."""

    nombre = models.CharField(max_length=150)
    especialidad = models.CharField(max_length=120, blank=True)
    factura = models.CharField(max_length=40, blank=True)
    telefono = models.CharField(max_length=40, blank=True, validators=[validar_telefono])
    ciudad = models.ForeignKey(
        Ciudad,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='id_ciudad',
        related_name='cuadrillas',
    )
    direccion = models.CharField(max_length=255, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['nombre']
        verbose_name_plural = 'Cuadrillas'
        constraints = [
            models.CheckConstraint(condition=telefono_ecuador(), name='cuadrilla_telefono'),
            models.UniqueConstraint(Lower('nombre'), name='cuadrilla_nombre_unico'),
        ]

    def __str__(self):
        return self.nombre


class Item(models.Model):
    nombre_item = models.CharField(max_length=200)
    descripcion_item = models.TextField(blank=True)
    modelo = models.ForeignKey(
        Modelo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
    )
    unidad = models.ForeignKey(
        UnidadMedida,
        on_delete=models.PROTECT,
        related_name='items',
        null=True,
        blank=True,
    )
    costo_item = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    stock_item = models.PositiveIntegerField(
        default=0,
        help_text='Unidades disponibles en bodega.',
    )
    observaciones_item = models.TextField(blank=True, null=True)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
    )

    class Meta:
        ordering = ['nombre_item']
        constraints = [
            models.CheckConstraint(condition=Q(costo_item__gte=0), name='item_costo_no_negativo'),
        ]

    def __str__(self):
        if self.modelo_id:
            return f'{self.nombre_item} ({self.modelo.nombre})'
        return self.nombre_item

    @property
    def marca_item(self):
        return self.modelo.marca.nombre if self.modelo_id else ''

    @property
    def modelo_item(self):
        return self.modelo.nombre if self.modelo_id else ''

    @property
    def unidad_item(self):
        return self.unidad.codigo if self.unidad_id else 'u.'


class HistorialProveedor(models.Model):
    """Alta y baja lógica de un proveedor. El registro no se borra."""

    proveedor = models.ForeignKey(
        Proveedor,
        on_delete=models.CASCADE,
        related_name='historiales',
    )
    fecha_activacion = models.DateTimeField()
    fecha_baja = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'historial_proveedor'
        verbose_name = 'Historial de proveedor'
        verbose_name_plural = 'Historial de proveedores'
        constraints = [
            models.UniqueConstraint(
                fields=['proveedor'],
                condition=Q(fecha_baja__isnull=True),
                name='una_vigencia_abierta_por_proveedor',
            ),
            models.CheckConstraint(
                condition=Q(fecha_baja__isnull=True) | Q(fecha_baja__gt=F('fecha_activacion')),
                name='historial_proveedor_fechas_coherentes',
            ),
        ]

    def __str__(self):
        return f'{self.proveedor}'


class HistorialItem(models.Model):
    """Alta y baja lógica de un ítem. El registro no se borra."""

    item = models.ForeignKey(
        Item,
        on_delete=models.CASCADE,
        related_name='historiales',
    )
    fecha_activacion = models.DateTimeField()
    fecha_baja = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'historial_item'
        verbose_name = 'Historial de ítem'
        verbose_name_plural = 'Historial de ítems'
        constraints = [
            models.UniqueConstraint(
                fields=['item'],
                condition=Q(fecha_baja__isnull=True),
                name='una_vigencia_abierta_por_item',
            ),
            models.CheckConstraint(
                condition=Q(fecha_baja__isnull=True) | Q(fecha_baja__gt=F('fecha_activacion')),
                name='historial_item_fechas_coherentes',
            ),
        ]

    def __str__(self):
        return f'{self.item}'
