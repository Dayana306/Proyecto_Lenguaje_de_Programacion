
# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Modelo para gestionar los libros digitales.

from django.db import models


class LibroDigital(models.Model):

    id_libro = models.AutoField(
        primary_key=True,
        db_column="id_libro"
    )

    titulo = models.CharField(
        max_length=200
    )

    autor = models.CharField(
        max_length=150
    )

    editorial = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    anio_publicacion = models.SmallIntegerField(
        null=True,
        blank=True
    )

    grado_destino = models.CharField(
        max_length=30,
        null=True,
        blank=True
    )

    categoria = models.CharField(
        max_length=100
    )

    descripcion = models.TextField(
        null=True,
        blank=True
    )

    url_archivo = models.CharField(
        max_length=500
    )

    formato = models.CharField(
        max_length=10
    )

    cantidad_licencias = models.IntegerField()

    estado = models.BooleanField(
        default=True
    )

    fecha_subida = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        db_table = "libro_digital"

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(anio_publicacion__isnull=True)
                    | models.Q(anio_publicacion__gt=0)
                ),
                name="chk_libro_anio"
            ),

            models.CheckConstraint(
                condition=models.Q(cantidad_licencias__gt=0),
                name="chk_libro_licencias"
            ),

            models.CheckConstraint(
                condition=models.Q(
                    formato__in=["PDF", "EPUB"]
                ),
                name="chk_libro_formato"
            )
        ]

    def __str__(self):
        return self.titulo
