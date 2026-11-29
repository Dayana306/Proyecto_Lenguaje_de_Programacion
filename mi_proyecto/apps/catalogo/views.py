from pathlib import Path

from django.contrib import messages
from django.core.files.storage import default_storage
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.clickjacking import xframe_options_sameorigin

from apps.autenticacion.decorators import requiere_roles
from apps.gestion_usuarios.models import Docente
from apps.gestion_libros.models import LibroDigital
from apps.prestamos.models import PrestamoDigital
from .forms import MaterialForm
from .models import HistorialBusqueda, Material


BOOK_COLORS = {
    "Literatura": "cover-gold",
    "Filosofía": "cover-blue",
    "Ciencia": "cover-violet",
    "Matemática": "cover-indigo",
}


def _catalog_queryset(request):
    books = LibroDigital.objects.filter(
        estado=True,
        cantidad_licencias__gt=0,
    )
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    grade = request.GET.get("grade", "").strip()
    author = request.GET.get("author", "").strip()
    filters = {
        key: value
        for key, value in {
            "category": category,
            "grade": grade,
            "author": author,
        }.items()
        if value
    }

    if query:
        books = books.filter(titulo__icontains=query) | books.filter(
            autor__icontains=query
        ) | books.filter(descripcion__icontains=query)
        books = books.distinct()
    if category:
        books = books.filter(categoria=category)
    if grade:
        books = books.filter(grado_destino=grade)
    if author:
        books = books.filter(autor=author)

    if request.method == "GET" and (query or filters):
        HistorialBusqueda.objects.create(
            usuario=request.usuario,
            termino_buscado=query or "Filtros de catálogo",
            filtros_aplicados=filters or None,
            cantidad_resultados=books.count(),
        )
    return books.order_by("titulo"), query, filters


def _catalog_books(books):
    return [
        {
            "id": book.pk,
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


def _material_rows():
    materials = Material.objects.filter(estado=True).select_related(
        "usuario_subio",
        "usuario_subio__usuario",
    ).order_by("-fecha_subida")
    for material in materials:
        material.file_available = default_storage.exists(material.url)
    return materials


def _search_rows(request):
    return HistorialBusqueda.objects.filter(usuario=request.usuario).order_by(
        "-fecha_busqueda"
    )[:5]


@requiere_roles("Estudiante")
def dashboard_estudiante(request):
    book_queryset, query, filters = _catalog_queryset(request)
    books = _catalog_books(book_queryset)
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
    categories = LibroDigital.objects.filter(
        estado=True,
        cantidad_licencias__gt=0,
    ).values_list("categoria", flat=True).distinct().order_by("categoria")
    grades = LibroDigital.objects.filter(
        estado=True,
        cantidad_licencias__gt=0,
    ).exclude(grado_destino__isnull=True).exclude(
        grado_destino=""
    ).values_list("grado_destino", flat=True).distinct().order_by("grado_destino")
    authors = LibroDigital.objects.filter(
        estado=True,
        cantidad_licencias__gt=0,
    ).values_list("autor", flat=True).distinct().order_by("autor")
    return render(
        request,
        "catalogo/dashboard_estudiante.html",
        {
            "books": books,
            "categories": categories,
            "grades": grades,
            "authors": authors,
            "query": query,
            "filters": filters,
            "loans": loan_rows,
            "materials": _material_rows(),
            "searches": _search_rows(request),
            "active_page": "student",
            "user_name": request.usuario.nombre_completo.split()[0],
            "book_count": LibroDigital.objects.filter(
                estado=True,
                cantidad_licencias__gt=0,
            ).count(),
            "loan_count": active_loans.count(),
            "pending_count": loans.filter(estado="Pendiente").count(),
        },
    )


@requiere_roles("Docente")
def dashboard_docente(request):
    teacher = get_object_or_404(Docente, usuario=request.usuario)
    if request.method == "POST":
        form = MaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            archivo = form.cleaned_data["archivo"]
            material.tipo_archivo = Path(archivo.name).suffix.lstrip(".").upper()
            material.url = default_storage.save(
                f"materiales/{teacher.pk}/{Path(archivo.name).name}",
                archivo,
            )
            material.usuario_subio = teacher
            material.save()
            messages.success(request, "El material se guardó correctamente.")
            return redirect("catalogo:docente")
    else:
        form = MaterialForm()

    book_queryset, query, filters = _catalog_queryset(request)
    books = _catalog_books(book_queryset)
    materials = _material_rows()
    loans_count = PrestamoDigital.objects.filter(
        usuario=request.usuario,
        estado="Aprobado",
    ).count()
    return render(
        request,
        "catalogo/dashboard_docente.html",
        {
            "books": books,
            "materials": materials,
            "material_form": form,
            "query": query,
            "filters": filters,
            "categories": LibroDigital.objects.filter(
                estado=True,
                cantidad_licencias__gt=0,
            ).values_list("categoria", flat=True).distinct().order_by("categoria"),
            "searches": _search_rows(request),
            "active_page": "teacher",
            "user_name": request.usuario.nombre_completo.split()[0],
            "book_count": LibroDigital.objects.filter(
                estado=True,
                cantidad_licencias__gt=0,
            ).count(),
            "loans_count": loans_count,
        },
    )


@requiere_roles("Estudiante", "Docente")
def visor_lectura(request):
    books = LibroDigital.objects.filter(
        estado=True,
        cantidad_licencias__gt=0,
    ).order_by("titulo")
    selected_book = None
    book_id = request.GET.get("libro")
    if book_id:
        selected_book = get_object_or_404(books, pk=book_id)
    role_home = (
        "catalogo:docente"
        if request.usuario.rol == "Docente"
        else "catalogo:estudiante"
    )
    return render(
        request,
        "catalogo/visor_lectura.html",
        {
            "active_page": "reader",
            "user_name": request.usuario.nombre_completo.split()[0],
            "books": books,
            "selected_book": selected_book,
            "file_available": (
                default_storage.exists(selected_book.url_archivo)
                if selected_book
                else False
            ),
            "role_home": role_home,
        },
    )


@requiere_roles("Estudiante", "Docente")
@xframe_options_sameorigin
def archivo_libro(request, libro_id):
    book = get_object_or_404(
        LibroDigital,
        pk=libro_id,
        estado=True,
        formato__in=["PDF", "EPUB"],
    )
    if not default_storage.exists(book.url_archivo):
        raise Http404("El archivo del libro no está disponible.")
    content_types = {"PDF": "application/pdf", "EPUB": "application/epub+zip"}
    return FileResponse(
        default_storage.open(book.url_archivo, "rb"),
        content_type=content_types[book.formato],
    )


@requiere_roles("Estudiante", "Docente")
def descargar_material(request, material_id):
    material = get_object_or_404(Material, pk=material_id, estado=True)
    if not default_storage.exists(material.url):
        raise Http404("El archivo del material no está disponible.")
    return FileResponse(
        default_storage.open(material.url, "rb"),
        as_attachment=True,
        filename=Path(material.url).name,
    )
