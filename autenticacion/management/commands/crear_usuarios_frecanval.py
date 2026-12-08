from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from autenticacion.models import Rol


class Command(BaseCommand):
    help = 'Crea 1 administrador y 3 usuarios de ventas (FRECANVAL).'

    def handle(self, *args, **options):
        User = get_user_model()
        users = [
            {
                'username': 'admin',
                'password': 'Admin123*',
                'rol': 'ADMINISTRADOR',
                'first_name': 'Admin',
                'last_name': 'FRECANVAL',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'ventas1',
                'password': 'ventas1',
                'rol': 'VENDEDOR',
                'first_name': 'Ventas',
                'last_name': 'Uno',
            },
            {
                'username': 'ventas2',
                'password': 'ventas2',
                'rol': 'VENDEDOR',
                'first_name': 'Ventas',
                'last_name': 'Dos',
            },
            {
                'username': 'ventas3',
                'password': 'ventas3',
                'rol': 'VENDEDOR',
                'first_name': 'Ventas',
                'last_name': 'Tres',
            },
        ]

        for data in users:
            rol = Rol.objects.get(codigo=data['rol'])
            user, created = User.objects.get_or_create(
                username=data['username'],
                defaults={
                    'rol': rol,
                    'first_name': data['first_name'],
                    'last_name': data['last_name'],
                    'is_staff': data.get('is_staff', False),
                    'is_superuser': data.get('is_superuser', False),
                    'is_active': True,
                },
            )
            user.set_password(data['password'])
            user.rol = rol
            user.first_name = data['first_name']
            user.last_name = data['last_name']
            user.is_staff = data.get('is_staff', False)
            user.is_superuser = data.get('is_superuser', False)
            user.is_active = True
            user.save()
            action = 'Creado' if created else 'Actualizado'
            self.stdout.write(self.style.SUCCESS(
                f"{action}: {user.username} ({user.get_rol_display()}) / pass: {data['password']}"
            ))
