from django.urls import path

from . import views

urlpatterns = [
    path('api/preguntar/', views.preguntar_ia, name='preguntar_ia'),
]
