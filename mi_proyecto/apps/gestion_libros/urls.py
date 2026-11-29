# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Define las rutas para gestionar y eliminar libros.

from django.urls import path

from . import views

app_name = "gestion_libros"

urlpatterns = [
    path("", views.gestionar_libros, name="gestionar"),
    path("<int:pk>/eliminar/", views.eliminar_libro, name="eliminar"),
]
