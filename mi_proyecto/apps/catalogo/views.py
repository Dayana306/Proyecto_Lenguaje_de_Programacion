# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Consulta libros, materiales y préstamos para los paneles.

from django.shortcuts import render

from apps.autenticacion.decorators import requiere_roles
from apps.catalogo.models import Material
from apps.gestion_libros.models import LibroDigital
from apps.gestion_usuarios.models import Docente
from apps.prestamos.models import PrestamoDigital


BOOK_COLORS = {
    "Literatura": "cover-gold",
    "Filosofía": "cover-blue",
    "Ciencia": "cover-violet",
    "Matemática": "cover-indigo",
}


def _catalog_books():
    books = LibroDigital.objects.filter(estado=True, cantidad_licencias__gt=0).order_by("titulo")
    return [
        {
            "title": book.titulo,
            "author": book.autor,
            "category": book.categoria,
            "grade": book.grado_destino or "Todos los grados",
            "year": book.anio_publicacion or "",
            "format": book.formato,
            "description": book.descripcion or "",
            "color": BOOK_COLORS.get(book.categoria, "cover-indigo"),
        }
        for book in books
    ]


@requiere_roles("Estudiante")
def dashboard_estudiante(request):
    books = _catalog_books()
    loans = PrestamoDigital.objects.filter(
        usuario=request.usuario,
    ).select_related("libro").order_by("-fecha_solicitud")
    active_loans = loans.filter(estado__in=["Pendiente", "Aprobado"])
    loan_rows = [{
        "title": loan.libro.titulo,
        "requested": loan.fecha_solicitud,
        "due": loan.fecha_expiracion,
        "status": loan.estado,
    } for loan in loans[:5]]
    return render(
        request,
        "catalogo/dashboard_estudiante.html",
        {
            "books": books,
            "categories": sorted({book["category"] for book in books}),
            "grades": sorted({book["grade"] for book in books}),
            "loans": loan_rows,
            "active_page": "student",
            "user_name": request.usuario.nombre_completo.split()[0],
            "book_count": len(books),
            "loan_count": active_loans.count(),
            "pending_count": loans.filter(estado="Pendiente").count(),
        },
    )


@requiere_roles("Docente")
def dashboard_docente(request):
    books = _catalog_books()
    teacher = Docente.objects.filter(usuario=request.usuario).first()
    materials = Material.objects.filter(
        usuario_subio=teacher,
        estado=True,
    ).order_by("-fecha_subida") if teacher else Material.objects.none()
    material_rows = [{
        "title": material.nombre,
        "subject": material.area or "Material educativo",
        "type": material.tipo_archivo,
    } for material in materials]
    loans_count = PrestamoDigital.objects.filter(
        usuario=request.usuario,
        estado="Aprobado",
    ).count()
    return render(
        request,
        "catalogo/dashboard_docente.html",
        {
            "books": books,
            "materials": material_rows,
            "active_page": "teacher",
            "user_name": request.usuario.nombre_completo.split()[0],
            "book_count": len(books),
            "loans_count": loans_count,
        },
    )


@requiere_roles("Estudiante", "Docente")
def visor_lectura(request):
    return render(
        request,
        "catalogo/visor_lectura.html",
        {
            "active_page": "reader",
            "user_name": request.usuario.nombre_completo.split()[0],
        },
    )
