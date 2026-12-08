from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower


class Rol(models.Model):
    """Catálogo de perfiles. El usuario no guarda el nombre del rol como texto."""

    class Codigo(models.TextChoices):
        ADMINISTRADOR = 'ADMINISTRADOR', 'Administrador'
        VENDEDOR = 'VENDEDOR', 'Vendedor'

    codigo = models.CharField(max_length=20, unique=True, choices=Codigo.choices)
    nombre = models.CharField(max_length=50)
    descripcion = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'rol'
        ordering = ['nombre']
        verbose_name = 'Rol'
        verbose_name_plural = 'Roles'

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    rol = models.ForeignKey(
        Rol,
        on_delete=models.PROTECT,
        related_name='usuarios',
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower('email'),
                condition=~Q(email=''),
                name='usuario_email_unico',
            ),
        ]

    def get_rol_display(self):
        return self.rol.nombre if self.rol_id else ''


class HistorialRol(models.Model):
    """Qué rol tuvo cada usuario, desde cuándo y hasta cuándo."""

    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='historial_roles',
    )
    rol = models.ForeignKey(
        Rol,
        on_delete=models.PROTECT,
        related_name='asignaciones',
    )
    fecha_activacion = models.DateTimeField()
    fecha_baja = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'historial_rol'
        ordering = ['-fecha_activacion']
        verbose_name = 'Historial de rol'
        verbose_name_plural = 'Historial de roles'
        constraints = [
            models.UniqueConstraint(
                fields=['usuario'],
                condition=Q(fecha_baja__isnull=True),
                name='un_rol_vigente_por_usuario',
            ),
            models.CheckConstraint(
                condition=Q(fecha_baja__isnull=True) | Q(fecha_baja__gt=F('fecha_activacion')),
                name='historial_rol_fechas_coherentes',
            ),
        ]

    def __str__(self):
        return f'{self.usuario} · {self.rol}'
