import django.db.models.deletion
from decimal import Decimal
from django.db import migrations, models
from django.db.models import Q


FUNCION_TOTALES = """
CREATE OR REPLACE FUNCTION recalcular_totales_cotizacion(p_cotizacion_id BIGINT)
RETURNS TABLE(subtotal NUMERIC(12,2), iva NUMERIC(12,2), total NUMERIC(12,2))
LANGUAGE plpgsql
AS $fn$
DECLARE
    v_subtotal NUMERIC(12,2);
    v_iva NUMERIC(12,2);
    v_total NUMERIC(12,2);
    v_iva_pct NUMERIC := 0.15;
BEGIN
    UPDATE cotizaciones_detallecotizacion AS d
    SET
        precio_unitario = ROUND(
            (
                COALESCE(d.precio_lista, 0)
                + COALESCE(d.mano_obra, 0)
                + COALESCE(d.movilizacion, 0)
                + COALESCE(d.materiales_instalacion, 0)
                + COALESCE(d.otros, 0)
            ) * (1 + COALESCE(d.margen, 0)),
            2
        ),
        subtotal = ROUND(
            ROUND(
                (
                    COALESCE(d.precio_lista, 0)
                    + COALESCE(d.mano_obra, 0)
                    + COALESCE(d.movilizacion, 0)
                    + COALESCE(d.materiales_instalacion, 0)
                    + COALESCE(d.otros, 0)
                ) * (1 + COALESCE(d.margen, 0)),
                2
            ) * d.cantidad,
            2
        )
    WHERE d.cotizacion_id = p_cotizacion_id;

    SELECT COALESCE(SUM(d.subtotal), 0)
      INTO v_subtotal
      FROM cotizaciones_detallecotizacion AS d
     WHERE d.cotizacion_id = p_cotizacion_id;

    v_iva := ROUND(v_subtotal * v_iva_pct, 2);
    v_total := ROUND(v_subtotal + v_iva, 2);

    UPDATE cotizaciones_cotizacion
       SET subtotal = v_subtotal,
           iva = v_iva,
           total = v_total
     WHERE id = p_cotizacion_id;

    RETURN QUERY SELECT v_subtotal, v_iva, v_total;
END;
$fn$;
"""


FUNCION_TOTALES_REVERSE = """
DROP FUNCTION IF EXISTS recalcular_totales_cotizacion(BIGINT);
"""


def rellenar_pais_cliente(apps, schema_editor):
    Cliente = apps.get_model('cotizaciones', 'Cliente')
    for cliente in Cliente.objects.select_related('ciudad__division').iterator():
        if cliente.pais_id or not cliente.ciudad_id:
            continue
        cliente.pais_id = cliente.ciudad.division.pais_id
        cliente.save(update_fields=['pais_id'])


def recalcular_cotizaciones(apps, schema_editor):
    Cotizacion = apps.get_model('cotizaciones', 'Cotizacion')
    with schema_editor.connection.cursor() as cursor:
        for pk in Cotizacion.objects.values_list('pk', flat=True):
            cursor.execute(
                'SELECT subtotal, iva, total FROM recalcular_totales_cotizacion(%s)',
                [pk],
            )
            cursor.fetchone()


class Migration(migrations.Migration):

    dependencies = [
        ('catalogos', '0014_proveedores_internacionales'),
        ('cotizaciones', '0015_cantidad_maxima'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='cliente',
            name='cliente_ruc_13',
        ),
        migrations.RemoveConstraint(
            model_name='cliente',
            name='cliente_telefono',
        ),
        migrations.AddField(
            model_name='cliente',
            name='pais',
            field=models.ForeignKey(
                blank=True,
                db_column='id_pais',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='clientes',
                to='catalogos.pais',
                verbose_name='País',
            ),
        ),
        migrations.AlterField(
            model_name='cliente',
            name='ruc',
            field=models.CharField(max_length=40),
        ),
        migrations.AlterField(
            model_name='cliente',
            name='telefono',
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AddConstraint(
            model_name='cliente',
            constraint=models.CheckConstraint(
                condition=Q(ruc__regex=r'^.{4,40}$'),
                name='cliente_identificacion_fiscal',
            ),
        ),
        migrations.AddField(
            model_name='cotizacion',
            name='subtotal',
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal('0.00'),
                max_digits=12,
            ),
        ),
        migrations.AddField(
            model_name='cotizacion',
            name='iva',
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal('0.00'),
                max_digits=12,
            ),
        ),
        migrations.AddField(
            model_name='cotizacion',
            name='total',
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal('0.00'),
                max_digits=12,
            ),
        ),
        migrations.RunSQL(FUNCION_TOTALES, FUNCION_TOTALES_REVERSE),
        migrations.RunPython(rellenar_pais_cliente, migrations.RunPython.noop),
        migrations.RunPython(recalcular_cotizaciones, migrations.RunPython.noop),
    ]
