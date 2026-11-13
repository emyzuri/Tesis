from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


import os

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


USER_SPECS = (
    {
        'username': 'admin',
        'rol': 'ADMINISTRADOR',
        'first_name': 'Admin',
        'last_name': 'FRECANVAL',
        'is_staff': True,
        'is_superuser': True,
        'password_env': 'FRECANVAL_ADMIN_PASSWORD',
    },
    {
        'username': 'ventas1',
        'rol': 'ASESOR',
        'first_name': 'Ventas',
        'last_name': 'Uno',
        'password_env': 'FRECANVAL_VENTAS1_PASSWORD',
    },
    {
        'username': 'ventas2',
        'rol': 'ASESOR',
        'first_name': 'Ventas',
        'last_name': 'Dos',
        'password_env': 'FRECANVAL_VENTAS2_PASSWORD',
    },
    {
        'username': 'ventas3',
        'rol': 'ASESOR',
        'first_name': 'Ventas',
        'last_name': 'Tres',
        'password_env': 'FRECANVAL_VENTAS3_PASSWORD',
    },
)


class Command(BaseCommand):
    help = (
        'Crea usuarios FRECANVAL usando contraseñas de variables de entorno; '
        'no cambia las contraseñas de usuarios existentes.'
    )

    def handle(self, *args, **options):
        User = get_user_model()
        passwords = {}
        for data in USER_SPECS:
            password = os.environ.get(data['password_env'])
            if not password:
                raise CommandError(
                    f"Configura la variable de entorno {data['password_env']}."
                )

            candidate = User(
                username=data['username'],
                first_name=data['first_name'],
                last_name=data['last_name'],
            )
            try:
                password_validation.validate_password(password, candidate)
            except ValidationError as exc:
                messages = '; '.join(exc.messages)
                raise CommandError(
                    f"Contraseña inválida en {data['password_env']}: {messages}"
                ) from exc
            passwords[data['username']] = password

        with transaction.atomic():
            for data in USER_SPECS:
                defaults = {
                    key: value
                    for key, value in data.items()
                    if key not in ('username', 'password_env')
                }
                defaults['is_active'] = True
                user, created = User.objects.get_or_create(
                    username=data['username'],
                    defaults=defaults,
                )
                if created:
                    user.set_password(passwords[user.username])
                else:
                    for key, value in defaults.items():
                        setattr(user, key, value)
                user.save()

                action = 'Creado' if created else 'Actualizado'
                self.stdout.write(self.style.SUCCESS(
                    f'{action}: {user.username} ({user.get_rol_display()})'
                ))
