from django.contrib import admin

from .models import Categoria, Ciudad, Cuadrilla, Division, Item, Marca, Modelo, Pais, Proveedor, UnidadMedida


@admin.register(Pais)
class PaisAdmin(admin.ModelAdmin):
    list_display = ('nombre_pais', 'codigo_iso')
    search_fields = ('nombre_pais', 'codigo_iso')


@admin.register(Division)
class DivisionAdmin(admin.ModelAdmin):
    list_display = ('nombre_division', 'tipo_division', 'pais')
    list_filter = ('tipo_division', 'pais')
    search_fields = ('nombre_division',)


@admin.register(Ciudad)
class CiudadAdmin(admin.ModelAdmin):
    list_display = ('nombre_ciudad', 'division')
    list_filter = ('division__pais', 'division')
    search_fields = ('nombre_ciudad',)


@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = (
        'nombre_proveedor',
        'contacto_proveedor',
        'telefono_proveedor',
        'ciudad',
        'email_proveedor',
    )
    search_fields = (
        'nombre_proveedor',
        'contacto_proveedor',
        'telefono_proveedor',
        'email_proveedor',
    )
    list_filter = ('division', 'ciudad')


@admin.register(Cuadrilla)
class CuadrillaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'especialidad', 'telefono', 'ciudad', 'factura')
    search_fields = ('nombre', 'especialidad', 'telefono')
    list_filter = ('especialidad', 'ciudad', 'factura')


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('nombre',)
    search_fields = ('nombre',)


@admin.register(Marca)
class MarcaAdmin(admin.ModelAdmin):
    list_display = ('nombre',)
    search_fields = ('nombre',)


@admin.register(Modelo)
class ModeloAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'marca')
    list_filter = ('marca',)
    search_fields = ('nombre', 'marca__nombre')


@admin.register(UnidadMedida)
class UnidadMedidaAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre')
    search_fields = ('codigo', 'nombre')


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        'nombre_item',
        'modelo',
        'unidad',
        'costo_item',
        'proveedor',
        'categoria',
    )
    search_fields = ('nombre_item', 'modelo__nombre', 'modelo__marca__nombre')
    list_filter = ('categoria', 'modelo__marca', 'proveedor')
    list_select_related = ('modelo__marca', 'unidad', 'proveedor', 'categoria')
