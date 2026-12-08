from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0012_quitar_clasificacion_excel'),
    ]

    operations = [
        migrations.RemoveField(model_name='cotizacion', name='forma_pago'),
    ]
