from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


def recortar_cantidades(apps, schema_editor):
    Detalle = apps.get_model('cotizaciones', 'DetalleCotizacion')
    Detalle.objects.filter(cantidad__gt=1000).update(cantidad=1000)
    Detalle.objects.filter(cantidad__lt=1).update(cantidad=1)


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0014_geografia_estado_observaciones'),
    ]

    operations = [
        migrations.RunPython(recortar_cantidades, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='detallecotizacion',
            name='cantidad',
            field=models.IntegerField(
                validators=[
                    MinValueValidator(1),
                    MaxValueValidator(1000, message='La cantidad máxima por ítem es 1.000.'),
                ],
            ),
        ),
        migrations.AddConstraint(
            model_name='detallecotizacion',
            constraint=models.CheckConstraint(
                condition=models.Q(('cantidad__lte', 1000)),
                name='detalle_cantidad_maxima',
            ),
        ),
    ]
