from django.db import migrations, models


def borrar_listas_de_la_cotizacion(apps, schema_editor):
    OpcionLista = apps.get_model('catalogos', 'OpcionLista')
    OpcionLista.objects.filter(catalogo__in=['PREVENTA', 'LINEA', 'MARCA']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0008_vigencias_separadas'),
    ]

    operations = [
        migrations.RunPython(borrar_listas_de_la_cotizacion, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='opcionlista',
            name='catalogo',
            field=models.CharField(
                choices=[('ESPECIALIDAD', 'Especialidad de cuadrilla')],
                max_length=20,
                verbose_name='Catálogo',
            ),
        ),
    ]
