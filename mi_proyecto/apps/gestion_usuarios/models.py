
# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Modelos para la gestion de usuarios,
# estudiantes y docentes.

from django.db import models


# Modelo principal de usuarios
class Usuario(models.Model):

    ROLES = [
        ("Estudiante", "Estudiante"),
        ("Docente", "Docente"),
        ("Bibliotecario", "Bibliotecario"),
    ]

    id_usuario = models.AutoField(
        primary_key=True,
        db_column="id_usuario"
    )

    nombre_completo = models.CharField(
        max_length=150
    )

    correo_electronico = models.EmailField(
        max_length=150,
        unique=True
    )

    # Almacenara el hash de la contraseña, no texto plano.
    contrasenia = models.CharField(
        max_length=255
    )

    rol = models.CharField(
        max_length=30,
        choices=ROLES
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    estado = models.BooleanField(
        default=True
    )

    class Meta:
        db_table = "usuario"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    rol__in=[
                        "Estudiante",
                        "Docente",
                        "Bibliotecario"
                    ]
                ),
                name="chk_usuario_rol"
            )
        ]

    def __str__(self):
        return self.nombre_completo


# Modelo de estudiantes
class Estudiante(models.Model):

    id_estudiante = models.AutoField(
        primary_key=True,
        db_column="id_estudiante"
    )

    grado = models.CharField(
        max_length=30
    )

    seccion = models.CharField(
        max_length=10
    )

    codigo = models.CharField(
        max_length=30,
        unique=True
    )

    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        db_column="id_usuario",
        related_name="estudiante"
    )

    class Meta:
        db_table = "estudiante"

    def __str__(self):
        return self.codigo


# Modelo de docentes
class Docente(models.Model):

    id_docente = models.AutoField(
        primary_key=True,
        db_column="id_docente"
    )

    area = models.CharField(
        max_length=100
    )

    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        db_column="id_usuario",
        related_name="docente"
    )

    class Meta:
        db_table = "docente"

    def __str__(self):
        return self.usuario.nombre_completo
