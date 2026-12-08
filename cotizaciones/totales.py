from django.db import connection


def aplicar_totales_cotizacion(cotizacion):
    """Recalcula líneas y cabecera con la función de PostgreSQL."""
    if cotizacion is None or not cotizacion.pk:
        return
    with connection.cursor() as cursor:
        cursor.execute(
            'SELECT subtotal, iva, total FROM recalcular_totales_cotizacion(%s)',
            [cotizacion.pk],
        )
        cursor.fetchone()
    cotizacion.refresh_from_db(fields=['subtotal', 'iva', 'total'])
