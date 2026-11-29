
# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Modelo para gestionar los prestamos digitales.

from django.db import models
from django.utils import timezone


class PrestamoDigital(models.Model):

    ESTADOS = [
        ("Pendiente", "Pendiente"),
        ("Aprobado", "Aprobado"),
        ("Rechazado", "Rechazado"),
        ("Devuelto", "Devuelto"),
        ("Vencido", "Vencido"),
    ]

    id_prestamo = models.AutoField(
        primary_key=True,
        db_column="id_prestamo"
    )

    usuario = models.ForeignKey(
        "gestion_usuarios.Usuario",
        on_delete=models.PROTECT,
        db_column="id_usuario",
        related_name="prestamos"
    )

    libro = models.ForeignKey(
        "gestion_libros.LibroDigital",
        on_delete=models.PROTECT,
        db_column="id_libro",
        related_name="prestamos"
    )

    bibliotecario = models.ForeignKey(
        "gestion_usuarios.Usuario",
        on_delete=models.PROTECT,
        db_column="id_bibliotecario",
        related_name="prestamos_gestionados",
        null=True,
        blank=True
    )

    fecha_solicitud = models.DateTimeField(
        default=timezone.now
    )

    fecha_aprobacion = models.DateTimeField(
        null=True,
        blank=True
    )

    fecha_expiracion = models.DateTimeField(
        null=True,
        blank=True
    )

    fecha_devolucion = models.DateTimeField(
        null=True,
        blank=True
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="Pendiente"
    )

    class Meta:
        db_table = "prestamo_digital"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    estado__in=[
                        "Pendiente",
                        "Aprobado",
                        "Rechazado",
                        "Devuelto",
                        "Vencido"
                    ]
                ),
                name="chk_prestamo_estado"
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(fecha_aprobacion__isnull=True)
                    | models.Q(
                        fecha_aprobacion__gte=models.F("fecha_solicitud")
                    )
                ),
                name="chk_prestamo_fecha_aprobacion"
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(fecha_expiracion__isnull=True)
                    | models.Q(fecha_aprobacion__isnull=True)
                    | models.Q(
                        fecha_expiracion__gte=models.F("fecha_aprobacion")
                    )
                ),
                name="chk_prestamo_fecha_expiracion"
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(fecha_devolucion__isnull=True)
                    | models.Q(fecha_aprobacion__isnull=False)
                ),
                name="chk_prestamo_fecha_devolucion"
            )
        ]

    def __str__(self):
        return f"Prestamo {self.id_prestamo} - {self.estado}"
