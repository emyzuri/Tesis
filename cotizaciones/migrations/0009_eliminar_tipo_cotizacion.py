from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0008_catalogos_de_cotizacion'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='cotizacion',
            name='tipo_cotizacion',
        ),
        migrations.DeleteModel(
            name='TipoCotizacion',
        ),
    ]
