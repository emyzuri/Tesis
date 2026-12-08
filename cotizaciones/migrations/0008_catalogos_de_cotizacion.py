import django.db.models.deletion
import django.db.models.functions.text
from django.db import migrations, models


TIPOS_PROYECTO = (
    'Cableado',
    'Garantías',
    'Hardware',
    'Implementación',
    'Licencias',
    'Mantenimiento',
    'Módulos',
    'Servicios Marca',
    'Servidores',
    'Soporte',
    'Suscripciones',
    'Terceros',
    'Capacitacion',
)


def _asegurar(modelo, nombre):
    nombre = (nombre or '').strip()
    if not nombre:
        return None
    existente = modelo.objects.filter(nombre__iexact=nombre).first()
    if existente:
        return existente
    return modelo.objects.create(nombre=nombre)


def enlazar_catalogos(apps, schema_editor):
    TipoCotizacion = apps.get_model('cotizaciones', 'TipoCotizacion')
    TipoProyecto = apps.get_model('cotizaciones', 'TipoProyecto')
    FormaFacturacion = apps.get_model('cotizaciones', 'FormaFacturacion')
    OpcionLista = apps.get_model('catalogos', 'OpcionLista')
    Cotizacion = apps.get_model('cotizaciones', 'Cotizacion')
    Detalle = apps.get_model('cotizaciones', 'DetalleCotizacion')

    for nombre in TIPOS_PROYECTO:
        _asegurar(TipoProyecto, nombre)
    for valor in OpcionLista.objects.filter(catalogo='TIPO_PROYECTO').values_list('valor', flat=True):
        _asegurar(TipoProyecto, valor)
    _asegurar(TipoCotizacion, 'Proyecto')
    _asegurar(FormaFacturacion, 'Factura electrónica')

    for cotizacion in Cotizacion.objects.all():
        cotizacion.tipo_cotizacion = _asegurar(TipoCotizacion, cotizacion.tipo)
        cotizacion.tipo_proyecto_ref = _asegurar(TipoProyecto, cotizacion.tipo_proyecto)
        cotizacion.forma_facturacion_ref = _asegurar(FormaFacturacion, cotizacion.forma_facturacion)
        cotizacion.save(update_fields=[
            'tipo_cotizacion',
            'tipo_proyecto_ref',
            'forma_facturacion_ref',
        ])

    for detalle in Detalle.objects.all():
        detalle.tipo_proyecto_ref = _asegurar(TipoProyecto, detalle.tipo_proyecto)
        detalle.save(update_fields=['tipo_proyecto_ref'])

    OpcionLista.objects.filter(catalogo__in=['TIPO_PROYECTO', 'FACTURA']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0008_vigencias_separadas'),
        ('cotizaciones', '0007_correccion_modelo'),
    ]

    operations = [
        migrations.CreateModel(
            name='TipoCotizacion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
            ],
            options={
                'verbose_name': 'Tipo de cotización',
                'verbose_name_plural': 'Tipos de cotización',
                'db_table': 'tipo_cotizacion',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='TipoProyecto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
            ],
            options={
                'verbose_name': 'Tipo de proyecto',
                'verbose_name_plural': 'Tipos de proyecto',
                'db_table': 'tipo_proyecto',
                'ordering': ['nombre'],
            },
        ),
        migrations.CreateModel(
            name='FormaFacturacion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=150)),
            ],
            options={
                'verbose_name': 'Forma de facturación',
                'verbose_name_plural': 'Formas de facturación',
                'db_table': 'forma_facturacion',
                'ordering': ['nombre'],
            },
        ),
        migrations.AddConstraint(
            model_name='tipocotizacion',
            constraint=models.UniqueConstraint(django.db.models.functions.text.Lower('nombre'), name='tipo_cotizacion_nombre_unico'),
        ),
        migrations.AddConstraint(
            model_name='tipoproyecto',
            constraint=models.UniqueConstraint(django.db.models.functions.text.Lower('nombre'), name='tipo_proyecto_nombre_unico'),
        ),
        migrations.AddConstraint(
            model_name='formafacturacion',
            constraint=models.UniqueConstraint(django.db.models.functions.text.Lower('nombre'), name='forma_facturacion_nombre_unico'),
        ),
        migrations.AddField(
            model_name='cotizacion',
            name='tipo_cotizacion',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='cotizaciones', to='cotizaciones.tipocotizacion', verbose_name='Tipo de cotización'),
        ),
        migrations.AddField(
            model_name='cotizacion',
            name='tipo_proyecto_ref',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='cotizaciones', to='cotizaciones.tipoproyecto', verbose_name='Tipo de proyecto'),
        ),
        migrations.AddField(
            model_name='cotizacion',
            name='forma_facturacion_ref',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='cotizaciones', to='cotizaciones.formafacturacion', verbose_name='Forma de facturación'),
        ),
        migrations.AddField(
            model_name='detallecotizacion',
            name='tipo_proyecto_ref',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='detalles', to='cotizaciones.tipoproyecto', verbose_name='Tipo de proyecto'),
        ),
        migrations.RunPython(enlazar_catalogos, migrations.RunPython.noop),
        migrations.RemoveField(model_name='cotizacion', name='tipo'),
        migrations.RemoveField(model_name='cotizacion', name='tipo_proyecto'),
        migrations.RemoveField(model_name='cotizacion', name='forma_facturacion'),
        migrations.RemoveField(model_name='detallecotizacion', name='tipo_proyecto'),
        migrations.RenameField(model_name='cotizacion', old_name='tipo_proyecto_ref', new_name='tipo_proyecto'),
        migrations.RenameField(model_name='cotizacion', old_name='forma_facturacion_ref', new_name='forma_facturacion'),
        migrations.RenameField(model_name='detallecotizacion', old_name='tipo_proyecto_ref', new_name='tipo_proyecto'),
    ]
