# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Define las rutas de inicio de sesión y cierre de sesión.

from django.urls import path

from . import views

app_name = "autenticacion"

urlpatterns = [
    path("", views.login, name="login"),
    path("salir/", views.logout, name="logout"),
    path("recuperar-clave/", views.recuperar_clave, name="recuperar_clave"),
]
