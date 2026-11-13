from django.db import migrations, models

import cotizaciones.fields


def cifrar_telefonos(apps, schema_editor):
    from cotizaciones.utils import cifrar

    Cliente = apps.get_model('cotizaciones', 'Cliente')
    Cotizacion = apps.get_model('cotizaciones', 'Cotizacion')
    database = schema_editor.connection.alias

    for model, field_name in (
        (Cliente, 'telefono'),
        (Cotizacion, 'cliente_telefono'),
    ):
        for record in model.objects.using(database).exclude(**{field_name: ''}).iterator():
            value = getattr(record, field_name)
            if not value.startswith('gAAAA'):
                setattr(record, field_name, cifrar(value))
                record.save(using=database, update_fields=[field_name])


def descifrar_telefonos(apps, schema_editor):
    from cotizaciones.utils import descifrar

    Cliente = apps.get_model('cotizaciones', 'Cliente')
    Cotizacion = apps.get_model('cotizaciones', 'Cotizacion')
    database = schema_editor.connection.alias

    for model, field_name in (
        (Cliente, 'telefono'),
        (Cotizacion, 'cliente_telefono'),
    ):
        for record in model.objects.using(database).exclude(**{field_name: ''}).iterator():
            value = getattr(record, field_name)
            if value.startswith('gAAAA'):
                setattr(record, field_name, descifrar(value))
                record.save(using=database, update_fields=[field_name])


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0005_pdf_por_anio'),
    ]

    operations = [
        migrations.AlterField(
            model_name='cliente',
            name='telefono',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AlterField(
            model_name='cotizacion',
            name='cliente_telefono',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.RunPython(cifrar_telefonos, descifrar_telefonos),
        migrations.AlterField(
            model_name='cliente',
            name='telefono',
            field=cotizaciones.fields.EncryptedCharField(blank=True, max_length=255),
        ),
        migrations.AlterField(
            model_name='cotizacion',
            name='cliente_telefono',
            field=cotizaciones.fields.EncryptedCharField(blank=True, max_length=255),
        ),
    ]
