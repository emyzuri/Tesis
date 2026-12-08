from django.apps import AppConfig


class AutenticacionConfig(AppConfig):
    name = 'autenticacion'

    def ready(self):
        from django.db.models.signals import post_save
        from django.dispatch import receiver

        from autenticacion.models import Usuario
        from autenticacion.roles import abrir_rol, cerrar_rol

        @receiver(post_save, sender=Usuario)
        def historial_inicial(sender, instance, created, **kwargs):
            if not created:
                return
            abrir_rol(instance, instance.rol)
            if not instance.is_active:
                cerrar_rol(instance)
