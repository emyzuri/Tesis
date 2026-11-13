from django.db import migrations, models

import cotizaciones.fields


def cifrar_rucs_cliente(apps, schema_editor):
    from cotizaciones.utils import cifrar, descifrar, huella_ruc

    Cliente = apps.get_model('cotizaciones', 'Cliente')
    database = schema_editor.connection.alias

    for cliente in Cliente.objects.using(database).iterator():
        ruc = cliente.ruc or ''
        if ruc.startswith('gAAAA'):
            ruc = descifrar(ruc)
        cliente.ruc_fingerprint = huella_ruc(ruc)
        if ruc:
            cliente.ruc = cifrar(ruc)
        cliente.save(using=database, update_fields=['ruc', 'ruc_fingerprint'])


def descifrar_rucs_cliente(apps, schema_editor):
    from cotizaciones.utils import descifrar

    Cliente = apps.get_model('cotizaciones', 'Cliente')
    database = schema_editor.connection.alias

    for cliente in Cliente.objects.using(database).iterator():
        ruc = cliente.ruc or ''
        if ruc.startswith('gAAAA'):
            cliente.ruc = descifrar(ruc)
        cliente.ruc_fingerprint = ''
        cliente.save(using=database, update_fields=['ruc', 'ruc_fingerprint'])


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0006_cifrar_telefonos'),
    ]

    operations = [
        migrations.AddField(
            model_name='cliente',
            name='ruc_fingerprint',
            field=models.CharField(
                blank=True,
                db_index=True,
                editable=False,
                max_length=64,
            ),
        ),
        migrations.AlterField(
            model_name='cliente',
            name='ruc',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.RunPython(cifrar_rucs_cliente, descifrar_rucs_cliente),
        migrations.AlterField(
            model_name='cliente',
            name='ruc',
            field=cotizaciones.fields.EncryptedCharField(blank=True, max_length=255),
        ),
    ]
