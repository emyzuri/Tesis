import django.db.models.deletion
from django.db import migrations, models

from catalogos.geografia import sembrar_geografia


def sembrar_paises(apps, schema_editor):
    sembrar_geografia(apps)


def rellenar_pais_proveedor(apps, schema_editor):
    Proveedor = apps.get_model('catalogos', 'Proveedor')
    for proveedor in Proveedor.objects.select_related('ciudad__division', 'division').iterator():
        campos = []
        pais_id = proveedor.pais_id
        if not pais_id and proveedor.division_id:
            pais_id = proveedor.division.pais_id
        if not pais_id and proveedor.ciudad_id:
            pais_id = proveedor.ciudad.division.pais_id
        if pais_id and proveedor.pais_id != pais_id:
            proveedor.pais_id = pais_id
            campos.append('pais_id')
        if proveedor.ciudad_id and not proveedor.division_id:
            proveedor.division_id = proveedor.ciudad.division_id
            campos.append('division_id')
        if campos:
            proveedor.save(update_fields=campos)


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0013_geografia_nombres_historial'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='proveedor',
            name='proveedor_telefono',
        ),
        migrations.AddField(
            model_name='proveedor',
            name='identificacion_fiscal',
            field=models.CharField(
                blank=True,
                help_text='RUC en Ecuador (13 dígitos). EIN u otro identificador en el extranjero.',
                max_length=40,
                verbose_name='RUC / Tax ID',
            ),
        ),
        migrations.AddField(
            model_name='proveedor',
            name='pais',
            field=models.ForeignKey(
                blank=True,
                db_column='id_pais',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='proveedores',
                to='catalogos.pais',
                verbose_name='País',
            ),
        ),
        migrations.AlterField(
            model_name='proveedor',
            name='telefono_proveedor',
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AlterField(
            model_name='proveedor',
            name='division',
            field=models.ForeignKey(
                blank=True,
                db_column='id_division',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='proveedores',
                to='catalogos.division',
                verbose_name='Provincia / Estado',
            ),
        ),
        migrations.RunPython(sembrar_paises, migrations.RunPython.noop),
        migrations.RunPython(rellenar_pais_proveedor, migrations.RunPython.noop),
    ]
