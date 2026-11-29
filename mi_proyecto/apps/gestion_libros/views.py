# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Gestiona el catálogo de libros mediante el ORM de Django.

from django.core.files.storage import default_storage
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from apps.autenticacion.decorators import requiere_roles
from .forms import LibroDigitalForm
from .models import LibroDigital


@requiere_roles("Bibliotecario")
def gestionar_libros(request):
    book_id = request.POST.get("id_libro") if request.method == "POST" else None
    book = get_object_or_404(LibroDigital, pk=book_id) if book_id else None

    if request.method == "POST":
        form = LibroDigitalForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            saved_book = form.save(commit=False)
            archivo = form.cleaned_data.get("archivo")
            if archivo:
                saved_book.url_archivo = default_storage.save(
                    f"libros/{archivo.name}",
                    archivo,
                )
            saved_book.save()
            return redirect("gestion_libros:gestionar")
    else:
        form = LibroDigitalForm(instance=book)

    books = LibroDigital.objects.all().order_by("titulo")
    context = {
        "books": books,
        "form": form,
        "editing_book": book,
        "categories": books.values_list("categoria", flat=True).distinct().order_by("categoria"),
        "book_count": books.count(),
        "available_count": books.filter(estado=True, cantidad_licencias__gt=0).count(),
        "low_stock_count": books.filter(
            estado=True,
            cantidad_licencias__lte=5,
        ).count(),
        "category_count": books.values("categoria").distinct().count(),
        "active_page": "books",
        "user_name": "Bibliotecario",
    }
    return render(request, "gestion_libros/gestionar_libros.html", context)


@requiere_roles("Bibliotecario")
def eliminar_libro(request, pk):
    if request.method == "POST":
        book = get_object_or_404(LibroDigital, pk=pk)
        try:
            book.delete()
        except ProtectedError:
            books = LibroDigital.objects.all().order_by("titulo")
            context = {
                "books": books,
                "form": LibroDigitalForm(),
                "categories": books.values_list("categoria", flat=True).distinct().order_by("categoria"),
                "book_count": books.count(),
                "available_count": books.filter(estado=True, cantidad_licencias__gt=0).count(),
                "low_stock_count": books.filter(
                    estado=True,
                    cantidad_licencias__lte=5,
                ).count(),
                "category_count": books.values("categoria").distinct().count(),
                "active_page": "books",
                "user_name": "Bibliotecario",
                "error_message": "No se puede eliminar el libro porque tiene préstamos asociados.",
            }
            return render(
                request,
                "gestion_libros/gestionar_libros.html",
                context,
                status=409,
            )
    return redirect("gestion_libros:gestionar")
