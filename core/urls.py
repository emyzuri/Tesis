"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import include, path

from autenticacion.views import (
    FrecanvalLoginView,
    crear_vendedor,
    dashboard_view,
    editar_vendedor,
    guardar_cuenta,
    home_view,
    lista_usuarios,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('usuarios/', lista_usuarios, name='lista_usuarios'),
    path('usuarios/cuenta/', guardar_cuenta, name='guardar_cuenta'),
    path('usuarios/nuevo/', crear_vendedor, name='crear_vendedor'),
    path('usuarios/<int:pk>/', editar_vendedor, name='editar_vendedor'),
    path(
        'login/',
        FrecanvalLoginView.as_view(),
        name='login',
    ),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('catalogos/', include('catalogos.urls')),
    path('cotizaciones/', include('cotizaciones.urls')),
    path('asistente/', include('asistente.urls')),
]

# Archivos subidos (PDFs). En Railway monta un volumen en MEDIA_ROOT para persistencia.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
