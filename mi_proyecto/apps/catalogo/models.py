
# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Modelos para materiales complementarios
# e historial de busquedas.

from django.db import models


# Materiales complementarios subidos por docentes
class Material(models.Model):

    id_material = models.AutoField(
        primary_key=True,
        db_column="id_material"
    )

    nombre = models.CharField(
        max_length=150
    )

    descripcion = models.TextField(
        null=True,
        blank=True
    )

    tipo_archivo = models.CharField(
        max_length=20
    )

    url = models.CharField(
        max_length=500
    )

    grado_destino = models.CharField(
        max_length=30,
        null=True,
        blank=True
    )

    area = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    fecha_subida = models.DateTimeField(
        auto_now_add=True
    )

    usuario_subio = models.ForeignKey(
        "gestion_usuarios.Docente",
        on_delete=models.PROTECT,
        db_column="usuario_subio",
        related_name="materiales"
    )

    estado = models.BooleanField(
        default=True
    )

    class Meta:
        db_table = "material"

    def __str__(self):
        return self.nombre


# Historial de busquedas realizadas por los usuarios
class HistorialBusqueda(models.Model):

    id_busqueda = models.AutoField(
        primary_key=True,
        db_column="id_busqueda"
    )

    usuario = models.ForeignKey(
        "gestion_usuarios.Usuario",
        on_delete=models.PROTECT,
        db_column="id_usuario",
        related_name="historial_busquedas"
    )

    termino_buscado = models.CharField(
        max_length=255
    )

    filtros_aplicados = models.JSONField(
        null=True,
        blank=True
    )

    cantidad_resultados = models.IntegerField(
        null=True,
        blank=True
    )

    fecha_busqueda = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        db_table = "historial_busqueda"

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(cantidad_resultados__isnull=True)
                    | models.Q(cantidad_resultados__gte=0)
                ),
                name="chk_busqueda_resultados"
            )
        ]

    def __str__(self):
        return self.termino_buscado
