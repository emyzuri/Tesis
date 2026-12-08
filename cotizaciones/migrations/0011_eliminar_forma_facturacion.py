from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0010_eliminar_tipo_proyecto'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='cotizacion',
            name='forma_facturacion',
        ),
        migrations.DeleteModel(
            name='FormaFacturacion',
        ),
    ]
