from django.urls import path

from . import views

app_name = "prestamos"

urlpatterns = [
    path("", views.gestionar_prestamos, name="gestionar"),
    path("solicitar/<int:libro_id>/", views.solicitar_prestamo, name="solicitar"),
]
