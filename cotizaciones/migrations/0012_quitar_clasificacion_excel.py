from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0011_eliminar_forma_facturacion'),
    ]

    operations = [
        migrations.RemoveField(model_name='cotizacion', name='presupuesto'),
        migrations.RemoveField(model_name='cotizacion', name='preventa_responsable'),
        migrations.RemoveField(model_name='cotizacion', name='linea_negocio'),
        migrations.RemoveField(model_name='cotizacion', name='marca'),
        migrations.RemoveField(model_name='detallecotizacion', name='preventa_responsable'),
        migrations.RemoveField(model_name='detallecotizacion', name='linea_negocio'),
        migrations.RemoveField(model_name='detallecotizacion', name='marca'),
        migrations.AlterField(
            model_name='cotizacion',
            name='numero_contrato',
            field=models.CharField(
                blank=True,
                help_text='Solo cuando la cotización es del sector público.',
                max_length=100,
                verbose_name='Número de contrato',
            ),
        ),
    ]
