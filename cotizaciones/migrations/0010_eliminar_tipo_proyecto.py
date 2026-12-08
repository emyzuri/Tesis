from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0009_eliminar_tipo_cotizacion'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='cotizacion',
            name='tipo_proyecto',
        ),
        migrations.RemoveField(
            model_name='detallecotizacion',
            name='tipo_proyecto',
        ),
        migrations.DeleteModel(
            name='TipoProyecto',
        ),
    ]
