from django.urls import path

from . import views

urlpatterns = [
    path('proveedores/', views.ProveedorListView.as_view(), name='lista_proveedores'),
    path('proveedores/crear/', views.ProveedorCreateView.as_view(), name='crear_proveedor'),
    path('proveedores/<int:pk>/editar/', views.ProveedorUpdateView.as_view(), name='editar_proveedor'),
    path('proveedores/<int:pk>/eliminar/', views.ProveedorDeleteView.as_view(), name='eliminar_proveedor'),
    path('categorias/', views.CategoriaListView.as_view(), name='lista_categorias'),
    path('categorias/crear/', views.CategoriaCreateView.as_view(), name='crear_categoria'),
    path('categorias/<int:pk>/editar/', views.CategoriaUpdateView.as_view(), name='editar_categoria'),
    path('categorias/<int:pk>/eliminar/', views.CategoriaDeleteView.as_view(), name='eliminar_categoria'),
    path('items/', views.ItemListView.as_view(), name='lista_items'),
    path('items/crear/', views.ItemCreateView.as_view(), name='crear_item'),
    path('items/<int:pk>/editar/', views.ItemUpdateView.as_view(), name='editar_item'),
    path('items/<int:pk>/eliminar/', views.ItemDeleteView.as_view(), name='eliminar_item'),
    path('cuadrillas/', views.CuadrillaListView.as_view(), name='lista_cuadrillas'),
    path('cuadrillas/crear/', views.CuadrillaCreateView.as_view(), name='crear_cuadrilla'),
    path('cuadrillas/<int:pk>/editar/', views.CuadrillaUpdateView.as_view(), name='editar_cuadrilla'),
    path('cuadrillas/<int:pk>/eliminar/', views.CuadrillaDeleteView.as_view(), name='eliminar_cuadrilla'),
    path('listas/', views.OpcionListaListView.as_view(), name='lista_opciones'),
    path('listas/crear/', views.OpcionListaCreateView.as_view(), name='crear_opcion_lista'),
    path('listas/<int:pk>/editar/', views.OpcionListaUpdateView.as_view(), name='editar_opcion_lista'),
    path('listas/<int:pk>/eliminar/', views.OpcionListaDeleteView.as_view(), name='eliminar_opcion_lista'),
]
