from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP


CENTAVO = Decimal('0.01')
CUATRO_DECIMALES = Decimal('0.0001')


def _distribuir_monto(monto, bases, base_total):
    exactos = [monto * base / base_total for base in bases]
    asignaciones = [
        exacto.quantize(CENTAVO, rounding=ROUND_DOWN)
        for exacto in exactos
    ]
    centavos_restantes = int(
        ((monto - sum(asignaciones, Decimal('0.00'))) / CENTAVO)
        .to_integral_value()
    )
    residuos = sorted(
        range(len(bases)),
        key=lambda indice: exactos[indice] - asignaciones[indice],
        reverse=True,
    )
    for indice in residuos[:centavos_restantes]:
        asignaciones[indice] += CENTAVO
    return asignaciones


def preparar_resumen_costos(cotizacion, detalles):
    """Calcula el costo puesto en Ecuador sin modificar los precios de venta."""
    costo_importacion = cotizacion.costo_importacion
    costo_nacionalizacion = cotizacion.costo_nacionalizacion
    bases_lista = [
        detalle.precio_lista * detalle.cantidad
        for detalle in detalles
    ]
    base_total = sum(bases_lista, Decimal('0.00'))

    if base_total <= 0:
        bases = [Decimal(max(detalle.cantidad, 0)) for detalle in detalles]
        base_total = sum(bases, Decimal('0.00'))
    else:
        bases = bases_lista

    if detalles and base_total <= 0:
        bases = [Decimal('1.00') for _ in detalles]
        base_total = Decimal(len(detalles))

    importacion_por_item = (
        _distribuir_monto(costo_importacion, bases, base_total)
        if detalles else []
    )
    nacionalizacion_por_item = (
        _distribuir_monto(costo_nacionalizacion, bases, base_total)
        if detalles else []
    )

    total_compras_ecuador = costo_importacion + costo_nacionalizacion
    cantidad_total = 0
    for detalle, importacion, nacionalizacion in zip(
        detalles,
        importacion_por_item,
        nacionalizacion_por_item,
    ):
        cantidad = max(detalle.cantidad, 0)
        costo_directo_total = detalle.costo_unitario * cantidad
        detalle.importacion_asignada = importacion
        detalle.nacionalizacion_asignada = nacionalizacion
        detalle.costo_ecuador_total = (
            costo_directo_total + importacion + nacionalizacion
        ).quantize(CENTAVO, rounding=ROUND_HALF_UP)
        detalle.costo_ecuador_unitario = (
            detalle.costo_ecuador_total / cantidad
            if cantidad
            else Decimal('0.00')
        ).quantize(CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
        total_compras_ecuador += costo_directo_total
        cantidad_total += cantidad

    total_compras_ecuador = total_compras_ecuador.quantize(
        CENTAVO,
        rounding=ROUND_HALF_UP,
    )
    subtotal_venta = cotizacion.subtotal
    utilidad_bruta = (subtotal_venta - total_compras_ecuador).quantize(
        CENTAVO,
        rounding=ROUND_HALF_UP,
    )
    margen_real = (
        (utilidad_bruta / subtotal_venta * Decimal('100')).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP,
        )
        if subtotal_venta
        else Decimal('0.00')
    )
    costo_unitario_ecuador = (
        (total_compras_ecuador / cantidad_total).quantize(
            CENTAVO,
            rounding=ROUND_HALF_UP,
        )
        if cantidad_total
        else Decimal('0.00')
    )

    return {
        'costo_importacion': costo_importacion,
        'costo_nacionalizacion': costo_nacionalizacion,
        'costo_unitario_ecuador': costo_unitario_ecuador,
        'total_compras_ecuador': total_compras_ecuador,
        'utilidad_bruta': utilidad_bruta,
        'margen_real': margen_real,
    }
