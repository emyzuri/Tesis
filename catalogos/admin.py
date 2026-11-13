from django.contrib import admin

from .models import Categoria, Cuadrilla, Item, OpcionLista, Proveedor


@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'contacto', 'telefono', 'ciudad', 'email')
    search_fields = ('nombre', 'contacto', 'ciudad', 'telefono', 'email')
    list_filter = ('ciudad',)


@admin.register(Cuadrilla)
class CuadrillaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'especialidad', 'telefono', 'ciudad', 'factura')
    search_fields = ('nombre', 'especialidad', 'ciudad', 'telefono')
    list_filter = ('especialidad', 'ciudad', 'factura')


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('nombre',)
    search_fields = ('nombre',)


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'modelo', 'marca', 'costo', 'proveedor', 'categoria')
    search_fields = ('nombre', 'modelo', 'marca')
    list_filter = ('categoria', 'marca', 'proveedor')


@admin.register(OpcionLista)
class OpcionListaAdmin(admin.ModelAdmin):
    list_display = ('tipo', 'valor', 'activo')
    list_filter = ('tipo', 'activo')
    search_fields = ('valor',)
