import django.core.validators
import django.db.models.deletion
from django.db import migrations, models
from django.db.models.functions import Lower

from catalogos.geografia import sembrar_ecuador


def sembrar(apps, schema_editor):
    sembrar_ecuador(apps)


def mapear_ciudades_catalogo(apps, schema_editor):
    Ciudad = apps.get_model('catalogos', 'Ciudad')
    Proveedor = apps.get_model('catalogos', 'Proveedor')
    Cuadrilla = apps.get_model('catalogos', 'Cuadrilla')
    por_nombre = {c.nombre_ciudad.casefold(): c for c in Ciudad.objects.all()}

    for proveedor in Proveedor.objects.order_by('pk'):
        texto = (proveedor.ciudad_texto or '').strip()
        ciudad = por_nombre.get(texto.casefold())
        if ciudad:
            proveedor.ciudad_id = ciudad.pk
            proveedor.division_id = ciudad.division_id
            proveedor.save(update_fields=['ciudad_id', 'division_id'])

    for cuadrilla in Cuadrilla.objects.order_by('pk'):
        texto = (cuadrilla.ciudad_texto or '').strip()
        ciudad = por_nombre.get(texto.casefold())
        if ciudad:
            cuadrilla.ciudad_id = ciudad.pk
            cuadrilla.save(update_fields=['ciudad_id'])


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0012_eliminar_opcion_lista'),
    ]

    operations = [
        migrations.CreateModel(
            name='Pais',
            fields=[
                ('id_pais', models.AutoField(primary_key=True, serialize=False)),
                ('nombre_pais', models.CharField(max_length=100, unique=True)),
                ('codigo_iso', models.CharField(max_length=2, unique=True)),
            ],
            options={
                'verbose_name': 'País',
                'verbose_name_plural': 'Países',
                'db_table': 'pais',
                'ordering': ['nombre_pais'],
            },
        ),
        migrations.CreateModel(
            name='Division',
            fields=[
                ('id_division', models.AutoField(primary_key=True, serialize=False)),
                ('nombre_division', models.CharField(max_length=100)),
                ('tipo_division', models.CharField(
                    choices=[
                        ('PROVINCIA', 'Provincia'),
                        ('ESTADO', 'Estado'),
                        ('DEPARTAMENTO', 'Departamento'),
                        ('REGION', 'Región'),
                    ],
                    default='PROVINCIA',
                    max_length=20,
                )),
                ('pais', models.ForeignKey(
                    db_column='id_pais',
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='divisiones',
                    to='catalogos.pais',
                )),
            ],
            options={
                'verbose_name': 'División',
                'verbose_name_plural': 'Divisiones',
                'db_table': 'division',
                'ordering': ['nombre_division'],
                'unique_together': {('pais', 'nombre_division')},
            },
        ),
        migrations.CreateModel(
            name='Ciudad',
            fields=[
                ('id_ciudad', models.AutoField(primary_key=True, serialize=False)),
                ('nombre_ciudad', models.CharField(max_length=100)),
                ('division', models.ForeignKey(
                    db_column='id_division',
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='ciudades',
                    to='catalogos.division',
                )),
            ],
            options={
                'verbose_name': 'Ciudad',
                'verbose_name_plural': 'Ciudades',
                'db_table': 'ciudad',
                'ordering': ['nombre_ciudad'],
                'unique_together': {('division', 'nombre_ciudad')},
            },
        ),
        migrations.RunPython(sembrar, migrations.RunPython.noop),
        migrations.RemoveConstraint(model_name='proveedor', name='proveedor_nombre_unico'),
        migrations.RemoveConstraint(model_name='proveedor', name='proveedor_ciudad_ecuador'),
        migrations.RemoveConstraint(model_name='proveedor', name='proveedor_telefono'),
        migrations.RemoveConstraint(model_name='item', name='item_costo_no_negativo'),
        migrations.RemoveConstraint(model_name='cuadrilla', name='cuadrilla_ciudad_ecuador'),
        migrations.RenameField(model_name='proveedor', old_name='nombre', new_name='nombre_proveedor'),
        migrations.RenameField(model_name='proveedor', old_name='contacto', new_name='contacto_proveedor'),
        migrations.RenameField(model_name='proveedor', old_name='email', new_name='email_proveedor'),
        migrations.RenameField(model_name='proveedor', old_name='telefono', new_name='telefono_proveedor'),
        migrations.RenameField(model_name='proveedor', old_name='direccion', new_name='direccion_proveedor'),
        migrations.RenameField(model_name='proveedor', old_name='observaciones', new_name='observaciones_proveedor'),
        migrations.RenameField(model_name='proveedor', old_name='ciudad', new_name='ciudad_texto'),
        migrations.AddField(
            model_name='proveedor',
            name='division',
            field=models.ForeignKey(
                blank=True,
                db_column='id_division',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='proveedores',
                to='catalogos.division',
                verbose_name='Provincia',
            ),
        ),
        migrations.AddField(
            model_name='proveedor',
            name='ciudad',
            field=models.ForeignKey(
                blank=True,
                db_column='id_ciudad',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='proveedores',
                to='catalogos.ciudad',
            ),
        ),
        migrations.RenameField(model_name='cuadrilla', old_name='ciudad', new_name='ciudad_texto'),
        migrations.AddField(
            model_name='cuadrilla',
            name='ciudad',
            field=models.ForeignKey(
                blank=True,
                db_column='id_ciudad',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='cuadrillas',
                to='catalogos.ciudad',
            ),
        ),
        migrations.RunPython(mapear_ciudades_catalogo, migrations.RunPython.noop),
        migrations.RemoveField(model_name='proveedor', name='ciudad_texto'),
        migrations.RemoveField(model_name='cuadrilla', name='ciudad_texto'),
        migrations.AddConstraint(
            model_name='proveedor',
            constraint=models.UniqueConstraint(Lower('nombre_proveedor'), name='proveedor_nombre_unico'),
        ),
        migrations.AddConstraint(
            model_name='proveedor',
            constraint=models.CheckConstraint(
                condition=models.Q(telefono_proveedor='') | models.Q(telefono_proveedor__regex=r'^[0-9]{7,10}$'),
                name='proveedor_telefono',
            ),
        ),
        migrations.RenameField(model_name='item', old_name='nombre', new_name='nombre_item'),
        migrations.RenameField(model_name='item', old_name='descripcion', new_name='descripcion_item'),
        migrations.RenameField(model_name='item', old_name='modelo', new_name='modelo_item'),
        migrations.RenameField(model_name='item', old_name='unidad', new_name='unidad_item'),
        migrations.RenameField(model_name='item', old_name='marca', new_name='marca_item'),
        migrations.RenameField(model_name='item', old_name='costo', new_name='costo_item'),
        migrations.RenameField(model_name='item', old_name='stock', new_name='stock_item'),
        migrations.AddField(
            model_name='item',
            name='observaciones_item',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddConstraint(
            model_name='item',
            constraint=models.CheckConstraint(
                condition=models.Q(costo_item__gte=0),
                name='item_costo_no_negativo',
            ),
        ),
        migrations.RenameModel(old_name='VigenciaProveedor', new_name='HistorialProveedor'),
        migrations.RenameModel(old_name='VigenciaItem', new_name='HistorialItem'),
        migrations.AlterModelTable(name='historialproveedor', table='historial_proveedor'),
        migrations.AlterModelTable(name='historialitem', table='historial_item'),
        migrations.AlterField(
            model_name='historialproveedor',
            name='proveedor',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='historiales',
                to='catalogos.proveedor',
            ),
        ),
        migrations.AlterField(
            model_name='historialitem',
            name='item',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='historiales',
                to='catalogos.item',
            ),
        ),
        migrations.AlterModelOptions(
            name='historialproveedor',
            options={
                'verbose_name': 'Historial de proveedor',
                'verbose_name_plural': 'Historial de proveedores',
            },
        ),
        migrations.AlterModelOptions(
            name='historialitem',
            options={
                'verbose_name': 'Historial de ítem',
                'verbose_name_plural': 'Historial de ítems',
            },
        ),
        migrations.AlterModelOptions(
            name='proveedor',
            options={'ordering': ['nombre_proveedor'], 'verbose_name_plural': 'Proveedores'},
        ),
        migrations.AlterModelOptions(
            name='item',
            options={'ordering': ['nombre_item']},
        ),
        migrations.AlterField(
            model_name='item',
            name='costo_item',
            field=models.DecimalField(
                decimal_places=2,
                max_digits=10,
                validators=[django.core.validators.MinValueValidator(0)],
            ),
        ),
        migrations.AlterField(
            model_name='item',
            name='stock_item',
            field=models.PositiveIntegerField(
                default=0,
                help_text='Unidades disponibles en bodega.',
            ),
        ),
    ]
