from django.apps import AppConfig


class CatalogosConfig(AppConfig):
    name = 'catalogos'

    def ready(self):
        from django.db.models.signals import post_save
        from django.dispatch import receiver

        from catalogos.models import Item, Proveedor
        from catalogos.historial import asegurar_historial

        @receiver(post_save, sender=Proveedor)
        @receiver(post_save, sender=Item)
        def abrir_historial_inicial(sender, instance, created, **kwargs):
            if created:
                asegurar_historial(instance)
