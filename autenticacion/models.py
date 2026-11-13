from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    class Rol(models.TextChoices):
        ADMINISTRADOR = 'ADMINISTRADOR', 'Administrador'
        JEFE_VENTAS = 'JEFE_VENTAS', 'Ventas (líder)'
        ASESOR = 'ASESOR', 'Ventas'

    rol = models.CharField(
        max_length=20,
        choices=Rol.choices,
        default=Rol.ASESOR,
    )
