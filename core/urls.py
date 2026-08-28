from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/gerar/', views.gerar_mapa, name='gerar_mapa'),
]
