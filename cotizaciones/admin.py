from django.contrib import admin

from .models import Cliente, Cotizacion, DetalleCotizacion


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('razon_social', 'ruc', 'ciudad', 'telefono', 'estado_cliente')
    search_fields = ('razon_social', 'ruc')
    list_filter = ('estado_cliente', 'ciudad')


class DetalleInline(admin.TabularInline):
    model = DetalleCotizacion
    extra = 0


@admin.register(Cotizacion)
class CotizacionAdmin(admin.ModelAdmin):
    list_display = (
        'numero_cotizacion',
        'cliente_nombre',
        'asesor',
        'estado_cotizacion',
        'adjudicado_a',
        'fecha_creacion',
    )
    list_filter = ('estado_cotizacion', 'fecha_creacion')
    search_fields = ('numero_cotizacion', 'cliente__razon_social', 'cliente__ruc', 'adjudicado_a')

    @admin.display(description='Cliente', ordering='cliente__razon_social')
    def cliente_nombre(self, obj):
        return obj.cliente.razon_social

    inlines = [DetalleInline]


admin.site.register(DetalleCotizacion)
