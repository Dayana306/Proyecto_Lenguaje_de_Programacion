
# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Modelo para almacenar reportes estadisticos.

from django.db import models


class ReporteEstadistico(models.Model):

    FORMATOS = [
        ("PDF", "PDF"),
        ("EXCEL", "Excel"),
    ]

    id_reporte = models.AutoField(
        primary_key=True,
        db_column="id_reporte"
    )

    usuario = models.ForeignKey(
        "gestion_usuarios.Usuario",
        on_delete=models.PROTECT,
        db_column="id_usuario",
        related_name="reportes"
    )

    tipo = models.CharField(
        max_length=100
    )

    periodo_inicio = models.DateField(
        null=True,
        blank=True
    )

    periodo_fin = models.DateField(
        null=True,
        blank=True
    )

    fecha_generacion = models.DateTimeField(
        auto_now_add=True
    )

    formato = models.CharField(
        max_length=10,
        choices=FORMATOS
    )

    contenido = models.TextField(
        null=True,
        blank=True
    )

    class Meta:
        db_table = "reporte_estadistico"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    formato__in=["PDF", "EXCEL"]
                ),
                name="chk_reporte_formato"
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(periodo_inicio__isnull=True)
                    | models.Q(periodo_fin__isnull=True)
                    | models.Q(
                        periodo_inicio__lte=models.F("periodo_fin")
                    )
                ),
                name="chk_reporte_periodo"
            )
        ]

    def __str__(self):
        return self.tipo
