from django.contrib import admin

from .models import Cliente, Cotizacion, DetalleCotizacion
from .utils import huella_ruc


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('razon_social', 'ruc', 'ciudad', 'telefono', 'activo')
    search_fields = ('razon_social', 'contacto')
    list_filter = ('activo', 'ciudad')

    def get_search_results(self, request, queryset, search_term):
        queryset, may_have_duplicates = super().get_search_results(
            request,
            queryset,
            search_term,
        )
        if search_term:
            matching_ruc = self.model.objects.filter(
                ruc_fingerprint=huella_ruc(search_term),
            )
            queryset = queryset | matching_ruc
        return queryset, may_have_duplicates


class DetalleInline(admin.TabularInline):
    model = DetalleCotizacion
    extra = 0


@admin.register(Cotizacion)
class CotizacionAdmin(admin.ModelAdmin):
    list_display = (
        'numero_cotizacion',
        'cliente_nombre',
        'asesor',
        'estado',
        'adjudicado_a',
        'fecha_creacion',
    )
    list_filter = ('estado', 'fecha_creacion')
    search_fields = ('numero_cotizacion', 'cliente_nombre', 'cliente_ruc', 'adjudicado_a')
    inlines = [DetalleInline]


admin.site.register(DetalleCotizacion)
