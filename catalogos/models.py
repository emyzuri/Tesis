from django.db import models
from django.db import models
from django.db.models.functions import Lower, Trim


class Proveedor(models.Model):
    nombre = models.CharField(max_length=150)
    contacto = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    telefono = models.CharField(max_length=40, blank=True)
    ciudad = models.CharField(max_length=100, blank=True)
    direccion = models.CharField(max_length=255, blank=True)
    credito = models.CharField(max_length=100, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(
                Lower(Trim('nombre')),
                name='uq_proveedor_nombre_normalizado',
            ),
        ]
        verbose_name_plural = 'Proveedores'

    def __str__(self):
        return self.nombre


class Categoria(models.Model):
    """Equivalente a Línea de Negocio en el Excel (también se usa como categoría de ítem)."""

    nombre = models.CharField(max_length=100)

    class Meta:
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(
                Lower(Trim('nombre')),
                name='uq_categoria_nombre_normalizado',
            ),
        ]
        verbose_name_plural = 'Categorías'

    def __str__(self):
        return self.nombre


class OpcionLista(models.Model):
    """Listas de selección del Excel (hoja Listas)."""

    class Tipo(models.TextChoices):
        PREVENTA = 'PREVENTA', 'Preventa Responsable'
        LINEA = 'LINEA', 'Línea de Negocio'
        MARCA = 'MARCA', 'Marca'
        TIPO_PROYECTO = 'TIPO_PROYECTO', 'Tipo Proyecto'
        ESPECIALIDAD = 'ESPECIALIDAD', 'Especialidad'
        FACTURA = 'FACTURA', 'Factura'

    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    valor = models.CharField(max_length=120)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['tipo', 'valor']
        unique_together = [('tipo', 'valor')]
        verbose_name = 'Opción de lista'
        verbose_name_plural = 'Opciones de listas'

    def __str__(self):
        return f'{self.get_tipo_display()}: {self.valor}'


class Cuadrilla(models.Model):
    """Listado de trabajadores / cuadrillas del Excel."""

    nombre = models.CharField(max_length=150)
    especialidad = models.CharField(max_length=120, blank=True)
    factura = models.CharField(max_length=40, blank=True)
    telefono = models.CharField(max_length=40, blank=True)
    ciudad = models.CharField(max_length=100, blank=True)
    direccion = models.CharField(max_length=255, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['nombre']
        verbose_name_plural = 'Cuadrillas'

    def __str__(self):
        return self.nombre


class Item(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    modelo = models.CharField(max_length=100, blank=True)
    unidad = models.CharField(max_length=20, default='u.')
    marca = models.CharField(max_length=100, blank=True)
    costo = models.DecimalField(max_digits=10, decimal_places=2)

    proveedor = models.ForeignKey(
        Proveedor,
        on_delete=models.CASCADE
    )

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
    )

    class Meta:
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(
                Lower(Trim('nombre')),
                Lower(Trim('marca')),
                Lower(Trim('modelo')),
                'proveedor',
                name='uq_item_proveedor_nombre_marca_modelo',
            ),
        ]

    def __str__(self):
        if self.modelo:
            return f'{self.nombre} ({self.modelo})'
        return self.nombre
