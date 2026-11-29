from django.urls import path

from . import views

app_name = "catalogo"

urlpatterns = [
    path("estudiante/", views.dashboard_estudiante, name="estudiante"),
    path("docente/", views.dashboard_docente, name="docente"),
    path("lectura/", views.visor_lectura, name="visor_lectura"),
    path("lectura/<int:libro_id>/archivo/", views.archivo_libro, name="archivo_libro"),
    path("materiales/<int:material_id>/descargar/", views.descargar_material, name="descargar_material"),
]
