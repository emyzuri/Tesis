import django.db.models.deletion
from django.db import migrations, models


def copiar_vigencias(apps, schema_editor):
    Origen = apps.get_model('catalogos', 'VigenciaCatalogo')
    VigenciaProveedor = apps.get_model('catalogos', 'VigenciaProveedor')
    VigenciaItem = apps.get_model('catalogos', 'VigenciaItem')
    for fila in Origen.objects.all():
        if fila.proveedor_id:
            VigenciaProveedor.objects.create(
                proveedor_id=fila.proveedor_id,
                fecha_activacion=fila.fecha_activacion,
                fecha_baja=fila.fecha_baja,
            )
        elif fila.item_id:
            VigenciaItem.objects.create(
                item_id=fila.item_id,
                fecha_activacion=fila.fecha_activacion,
                fecha_baja=fila.fecha_baja,
            )


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0007_correccion_modelo'),
    ]

    operations = [
        migrations.CreateModel(
            name='VigenciaProveedor',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha_activacion', models.DateTimeField()),
                ('fecha_baja', models.DateTimeField(blank=True, null=True)),
                ('proveedor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='vigencias_nuevas', to='catalogos.proveedor')),
            ],
            options={
                'verbose_name': 'Vigencia de proveedor',
                'verbose_name_plural': 'Vigencias de proveedor',
                'db_table': 'vigencia_proveedor',
            },
        ),
        migrations.CreateModel(
            name='VigenciaItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha_activacion', models.DateTimeField()),
                ('fecha_baja', models.DateTimeField(blank=True, null=True)),
                ('item', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='vigencias_nuevas', to='catalogos.item')),
            ],
            options={
                'verbose_name': 'Vigencia de ítem',
                'verbose_name_plural': 'Vigencias de ítem',
                'db_table': 'vigencia_item',
            },
        ),
        migrations.RunPython(copiar_vigencias, migrations.RunPython.noop),
        migrations.DeleteModel(name='VigenciaCatalogo'),
        migrations.AlterField(
            model_name='vigenciaproveedor',
            name='proveedor',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='vigencias', to='catalogos.proveedor'),
        ),
        migrations.AlterField(
            model_name='vigenciaitem',
            name='item',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='vigencias', to='catalogos.item'),
        ),
        migrations.AddConstraint(
            model_name='vigenciaproveedor',
            constraint=models.UniqueConstraint(condition=models.Q(('fecha_baja__isnull', True)), fields=('proveedor',), name='una_vigencia_abierta_por_proveedor'),
        ),
        migrations.AddConstraint(
            model_name='vigenciaitem',
            constraint=models.UniqueConstraint(condition=models.Q(('fecha_baja__isnull', True)), fields=('item',), name='una_vigencia_abierta_por_item'),
        ),
        migrations.RenameField(
            model_name='opcionlista',
            old_name='tipo',
            new_name='catalogo',
        ),
        migrations.AlterField(
            model_name='opcionlista',
            name='catalogo',
            field=models.CharField(choices=[('PREVENTA', 'Preventa responsable'), ('LINEA', 'Línea de negocio'), ('MARCA', 'Marca'), ('ESPECIALIDAD', 'Especialidad de cuadrilla')], max_length=20, verbose_name='Catálogo'),
        ),
        migrations.AlterUniqueTogether(
            name='opcionlista',
            unique_together={('catalogo', 'valor')},
        ),
        migrations.AlterModelOptions(
            name='opcionlista',
            options={
                'ordering': ['catalogo', 'valor'],
                'verbose_name': 'Opción de lista',
                'verbose_name_plural': 'Opciones de listas',
            },
        ),
    ]
