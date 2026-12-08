import django.db.models.deletion
from django.db import migrations, models


def sembrar_roles(apps, schema_editor):
    Rol = apps.get_model('autenticacion', 'Rol')
    Rol.objects.create(
        codigo='ADMINISTRADOR',
        nombre='Administrador',
        descripcion='Gestiona usuarios, perfiles y todo el sistema.',
    )
    Rol.objects.create(
        codigo='VENDEDOR',
        nombre='Vendedor',
        descripcion='Registra cotizaciones y el catálogo.',
    )


def mover_roles(apps, schema_editor):
    Rol = apps.get_model('autenticacion', 'Rol')
    Usuario = apps.get_model('autenticacion', 'Usuario')
    Historial = apps.get_model('autenticacion', 'HistorialRol')
    admin = Rol.objects.get(codigo='ADMINISTRADOR')
    vendedor = Rol.objects.get(codigo='VENDEDOR')
    mapa = {
        'ADMINISTRADOR': admin,
        'ASESOR': vendedor,
        'JEFE_VENTAS': vendedor,
    }
    for usuario in Usuario.objects.all():
        usuario.rol_asignado = mapa.get(usuario.rol, vendedor)
        usuario.save(update_fields=['rol_asignado'])
    for fila in Historial.objects.all():
        fila.rol_asignado = mapa.get(fila.rol, vendedor)
        fila.save(update_fields=['rol_asignado'])


class Migration(migrations.Migration):

    dependencies = [
        ('autenticacion', '0003_correccion_modelo'),
    ]

    operations = [
        migrations.CreateModel(
            name='Rol',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(choices=[('ADMINISTRADOR', 'Administrador'), ('VENDEDOR', 'Vendedor')], max_length=20, unique=True)),
                ('nombre', models.CharField(max_length=50)),
                ('descripcion', models.CharField(blank=True, max_length=255)),
            ],
            options={
                'verbose_name': 'Rol',
                'verbose_name_plural': 'Roles',
                'db_table': 'rol',
                'ordering': ['nombre'],
            },
        ),
        migrations.RunPython(sembrar_roles, migrations.RunPython.noop),
        migrations.AddField(
            model_name='usuario',
            name='rol_asignado',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='usuarios', to='autenticacion.rol'),
        ),
        migrations.AddField(
            model_name='historialrol',
            name='rol_asignado',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='asignaciones', to='autenticacion.rol'),
        ),
        migrations.RunPython(mover_roles, migrations.RunPython.noop),
        migrations.RemoveField(model_name='usuario', name='rol'),
        migrations.RemoveField(model_name='historialrol', name='rol'),
        migrations.RenameField(model_name='usuario', old_name='rol_asignado', new_name='rol'),
        migrations.RenameField(model_name='historialrol', old_name='rol_asignado', new_name='rol'),
        migrations.AlterField(
            model_name='usuario',
            name='rol',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='usuarios', to='autenticacion.rol'),
        ),
        migrations.AlterField(
            model_name='historialrol',
            name='rol',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='asignaciones', to='autenticacion.rol'),
        ),
        migrations.AlterModelTable(name='historialrol', table='historial_rol'),
        migrations.AddConstraint(
            model_name='historialrol',
            constraint=models.UniqueConstraint(condition=models.Q(('fecha_baja__isnull', True)), fields=('usuario',), name='un_rol_vigente_por_usuario'),
        ),
    ]
