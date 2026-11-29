# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Define las rutas de administración de usuarios.

from django.urls import path

from . import views

app_name = "gestion_usuarios"

urlpatterns = [
    path("", views.gestionar_usuarios, name="gestionar"),
    path("<int:pk>/estado/", views.cambiar_estado, name="estado"),
    path("<int:pk>/eliminar/", views.eliminar_usuario, name="eliminar"),
]
