from django.urls import path

from . import views

urlpatterns = [
    path('exportar/', views.exportar_cotizaciones_excel, name='exportar_cotizaciones_excel'),
    path('repositorio/', views.repositorio_pdfs, name='repositorio_pdfs'),
    path('costos/', views.CostosListView.as_view(), name='lista_costos'),
    path('costos/nuevo/', views.IngresarCostoView.as_view(), name='ingresar_costo'),
    path('crear-cliente-seguro/', views.crear_cliente_seguro, name='crear_cliente_seguro'),
    path('api/clientes/<int:pk>/', views.api_cliente_detalle, name='api_cliente_detalle'),
    path('<int:pk>/costos/', views.HojaCostosView.as_view(), name='hoja_costos'),
    path('<int:pk>/', views.CotizacionDetailView.as_view(), name='detalle_cotizacion'),
    path(
        '<int:pk>/guardar-pendiente/',
        views.guardar_cotizacion_pendiente,
        name='guardar_cotizacion_pendiente',
    ),
    path(
        '<int:pk>/agregar-detalle/',
        views.DetalleCotizacionCreateView.as_view(),
        name='agregar_detalle',
    ),
    path(
        'detalle/<int:detalle_pk>/editar/',
        views.DetalleCotizacionUpdateView.as_view(),
        name='editar_detalle',
    ),
    path(
        'detalle/<int:detalle_pk>/eliminar/',
        views.eliminar_detalle_cotizacion,
        name='eliminar_detalle',
    ),
    path(
        '<int:pk>/estado/<str:nuevo_estado>/',
        views.cambiar_estado_cotizacion,
        name='cambiar_estado_cotizacion',
    ),
    path('<int:pk>/pdf/', views.exportar_cotizacion_pdf, name='exportar_pdf'),
]
