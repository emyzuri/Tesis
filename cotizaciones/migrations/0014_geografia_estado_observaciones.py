import django.db.models.deletion
from django.db import migrations, models


def copiar_estado_y_ciudad(apps, schema_editor):
    Cliente = apps.get_model('cotizaciones', 'Cliente')
    Ciudad = apps.get_model('catalogos', 'Ciudad')
    por_nombre = {c.nombre_ciudad.casefold(): c for c in Ciudad.objects.all()}
    for cliente in Cliente.objects.order_by('pk'):
        cambios = []
        if not cliente.activo:
            cliente.estado_cliente = 'INACTIVO'
            cambios.append('estado_cliente')
        texto = (cliente.ciudad_texto or '').strip()
        ciudad = por_nombre.get(texto.casefold())
        if ciudad:
            cliente.ciudad_id = ciudad.pk
            cambios.append('ciudad_id')
        if cambios:
            cliente.save(update_fields=cambios)


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0013_geografia_nombres_historial'),
        ('cotizaciones', '0013_eliminar_forma_pago'),
    ]

    operations = [
        migrations.RemoveConstraint(model_name='cliente', name='cliente_ciudad_ecuador'),
        migrations.RemoveField(model_name='cliente', name='contacto'),
        migrations.RemoveField(model_name='cliente', name='cargo'),
        migrations.AddField(
            model_name='cliente',
            name='estado_cliente',
            field=models.CharField(
                choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
                db_index=True,
                default='ACTIVO',
                max_length=20,
            ),
        ),
        migrations.RenameField(model_name='cliente', old_name='ciudad', new_name='ciudad_texto'),
        migrations.AddField(
            model_name='cliente',
            name='ciudad',
            field=models.ForeignKey(
                blank=True,
                db_column='id_ciudad',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='clientes',
                to='catalogos.ciudad',
            ),
        ),
        migrations.RunPython(copiar_estado_y_ciudad, migrations.RunPython.noop),
        migrations.RemoveField(model_name='cliente', name='activo'),
        migrations.RemoveField(model_name='cliente', name='ciudad_texto'),
        migrations.RenameField(model_name='cotizacion', old_name='estado', new_name='estado_cotizacion'),
        migrations.AddField(
            model_name='cotizacion',
            name='observaciones',
            field=models.TextField(
                blank=True,
                help_text='Motivo de rechazo, anulación o notas de entrega.',
                null=True,
            ),
        ),
    ]
