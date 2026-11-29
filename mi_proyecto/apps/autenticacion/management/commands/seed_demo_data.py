# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Carga usuarios y registros de ejemplo en PostgreSQL.

from datetime import datetime, timedelta

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from apps.catalogo.models import Material
from apps.gestion_libros.models import LibroDigital
from apps.gestion_usuarios.models import Docente, Estudiante, Usuario
from apps.prestamos.models import PrestamoDigital


PASSWORD = "Demo2026!"

USERS = [
    {
        "name": "Camila Fernández",
        "email": "camila.fernandez@demo.edu.pe",
        "role": "Estudiante",
        "code": "EST-2026-014",
        "grade": "4.° secundaria",
        "section": "A",
    },
    {
        "name": "María Elena Rojas",
        "email": "maria.rojas@demo.edu.pe",
        "role": "Docente",
        "area": "Comunicación",
    },
    {
        "name": "Valeria Torres",
        "email": "valeria.torres@demo.edu.pe",
        "role": "Estudiante",
        "code": "EST-2026-021",
        "grade": "4.° secundaria",
        "section": "B",
    },
    {
        "name": "Diego Paredes",
        "email": "diego.paredes@demo.edu.pe",
        "role": "Estudiante",
        "code": "EST-2026-029",
        "grade": "3.° secundaria",
        "section": "A",
    },
    {
        "name": "Jorge Castillo",
        "email": "jorge.castillo@demo.edu.pe",
        "role": "Bibliotecario",
    },
    {
        "name": "Lucía Salazar",
        "email": "lucia.salazar@demo.edu.pe",
        "role": "Estudiante",
        "code": "EST-2026-032",
        "grade": "5.° secundaria",
        "section": "A",
    },
    {
        "name": "Andrés Vega",
        "email": "andres.vega@demo.edu.pe",
        "role": "Estudiante",
        "code": "EST-2026-038",
        "grade": "2.° secundaria",
        "section": "B",
    },
]

BOOKS = [
    {
        "titulo": "Cien años de soledad",
        "autor": "Gabriel García Márquez",
        "categoria": "Literatura",
        "grado_destino": "4.° y 5.° secundaria",
        "anio_publicacion": 1967,
        "formato": "EPUB",
        "descripcion": "Una saga familiar que recorre la historia de Macondo.",
        "cantidad_licencias": 12,
    },
    {
        "titulo": "El mundo de Sofía",
        "autor": "Jostein Gaarder",
        "categoria": "Filosofía",
        "grado_destino": "3.° a 5.° secundaria",
        "anio_publicacion": 1991,
        "formato": "PDF",
        "descripcion": "Un recorrido por las grandes preguntas de la filosofía.",
        "cantidad_licencias": 8,
    },
    {
        "titulo": "La ciudad y los perros",
        "autor": "Mario Vargas Llosa",
        "categoria": "Literatura",
        "grado_destino": "4.° y 5.° secundaria",
        "anio_publicacion": 1963,
        "formato": "PDF",
        "descripcion": "Una novela sobre la vida y los vínculos en un colegio militar.",
        "cantidad_licencias": 4,
    },
    {
        "titulo": "Breve historia del tiempo",
        "autor": "Stephen Hawking",
        "categoria": "Ciencia",
        "grado_destino": "1.° a 5.° secundaria",
        "anio_publicacion": 1988,
        "formato": "EPUB",
        "descripcion": "Conceptos esenciales del universo explicados con claridad.",
        "cantidad_licencias": 10,
    },
    {
        "titulo": "El principito",
        "autor": "Antoine de Saint-Exupéry",
        "categoria": "Literatura",
        "grado_destino": "1.° y 2.° secundaria",
        "anio_publicacion": 1943,
        "formato": "PDF",
        "descripcion": "Un clásico sobre la amistad, la imaginación y el cuidado.",
        "cantidad_licencias": 16,
    },
    {
        "titulo": "Matemática para todos",
        "autor": "Rosa M. Salazar",
        "categoria": "Matemática",
        "grado_destino": "1.° a 3.° secundaria",
        "anio_publicacion": 2022,
        "formato": "PDF",
        "descripcion": "Retos y ejercicios para desarrollar el pensamiento lógico.",
        "cantidad_licencias": 6,
    },
]

LOANS = [
    ("Valeria Torres", "Cien años de soledad", 8, "Pendiente"),
    ("Diego Paredes", "El mundo de Sofía", 7, "Pendiente"),
    ("María Elena Rojas", "La ciudad y los perros", 6, "Aprobado"),
    ("Lucía Salazar", "Breve historia del tiempo", 4, "Rechazado"),
    ("Andrés Vega", "El principito", 3, "Aprobado"),
    ("Camila Fernández", "Cien años de soledad", 4, "Aprobado"),
    ("Camila Fernández", "El mundo de Sofía", 7, "Pendiente"),
]

MATERIALS = [
    ("Guía de comprensión lectora", "Comunicación", "PDF", "2.4 MB"),
    ("Láminas del sistema solar", "Ciencia y Tecnología", "PDF", "5.1 MB"),
    ("Fichas de razonamiento matemático", "Matemática", "PDF", "1.8 MB"),
]


class Command(BaseCommand):
    help = "Carga registros de demostración en PostgreSQL sin duplicarlos."

    @transaction.atomic
    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            raise CommandError("Este comando solo carga datos en PostgreSQL.")

        users = {}
        for data in USERS:
            user, created = Usuario.objects.get_or_create(
                correo_electronico=data["email"],
                defaults={
                    "nombre_completo": data["name"],
                    "contrasenia": make_password(PASSWORD),
                    "rol": data["role"],
                    "estado": True,
                },
            )
            if user.rol != data["role"]:
                raise CommandError(
                    f"El correo {data['email']} ya existe con otro rol; no se modificó."
                )
            users[data["name"]] = user
            if data["role"] == "Estudiante":
                Estudiante.objects.update_or_create(
                    usuario=user,
                    defaults={
                        "codigo": data["code"],
                        "grado": data["grade"],
                        "seccion": data["section"],
                    },
                )
            elif data["role"] == "Docente":
                Docente.objects.update_or_create(
                    usuario=user,
                    defaults={"area": data["area"]},
                )
            if created:
                self.stdout.write(f"Usuario creado: {data['email']}")
            else:
                self.stdout.write(f"Usuario existente, se conservó su contraseña: {data['email']}")

        books = {}
        for data in BOOKS:
            book, created = LibroDigital.objects.get_or_create(
                titulo=data["titulo"],
                autor=data["autor"],
                defaults={
                    "categoria": data["categoria"],
                    "grado_destino": data["grado_destino"],
                    "anio_publicacion": data["anio_publicacion"],
                    "formato": data["formato"],
                    "descripcion": data["descripcion"],
                    "url_archivo": f"libros/demo/{data['titulo'].lower().replace(' ', '-')}.{data['formato'].lower()}",
                    "editorial": "",
                    "cantidad_licencias": data["cantidad_licencias"],
                    "estado": True,
                },
            )
            books[data["titulo"]] = book
            if created:
                self.stdout.write(f"Libro creado: {book.titulo}")

        librarian = users["Jorge Castillo"]
        for person, title, day, status in LOANS:
            requested_at = timezone.make_aware(datetime(2026, 11, day, 9, 0))
            approved_at = requested_at + timedelta(days=1) if status == "Aprobado" else None
            PrestamoDigital.objects.get_or_create(
                usuario=users[person],
                libro=books[title],
                fecha_solicitud=requested_at,
                defaults={
                    "bibliotecario": librarian if status != "Pendiente" else None,
                    "estado": status,
                    "fecha_aprobacion": approved_at,
                    "fecha_expiracion": approved_at + timedelta(days=14) if approved_at else None,
                },
            )

        teacher = Docente.objects.get(usuario=users["María Elena Rojas"])
        for name, area, file_type, _size in MATERIALS:
            Material.objects.get_or_create(
                nombre=name,
                usuario_subio=teacher,
                defaults={
                    "descripcion": f"Material de apoyo para el área de {area}.",
                    "tipo_archivo": file_type,
                    "url": f"materiales/demo/{name.lower().replace(' ', '-')}.pdf",
                    "area": area,
                    "grado_destino": "Secundaria",
                    "estado": True,
                },
            )

        self.stdout.write(self.style.SUCCESS(
            "Datos demo listos. Contraseña para las cuentas nuevas: " + PASSWORD
        ))
