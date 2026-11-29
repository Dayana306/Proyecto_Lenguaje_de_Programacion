# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Calcula estadísticas a partir de libros, usuarios y préstamos.

from django.db.models import Count
from django.db.models.functions import ExtractMonth
from django.shortcuts import render
from django.utils import timezone

from apps.autenticacion.decorators import requiere_roles
from apps.gestion_libros.models import LibroDigital
from apps.gestion_usuarios.models import Usuario
from apps.prestamos.models import PrestamoDigital


MONTH_NAMES = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
]


@requiere_roles("Bibliotecario")
def generar_reportes(request):
    today = timezone.localdate()
    year_loans = PrestamoDigital.objects.filter(fecha_solicitud__year=today.year)
    monthly_counts = dict(
        year_loans.annotate(month=ExtractMonth("fecha_solicitud"))
        .annotate(total=Count("pk"))
        .values_list("month", "total")
    )
    popular_books = list(
        PrestamoDigital.objects.values("libro__titulo")
        .annotate(total=Count("pk"))
        .order_by("-total", "libro__titulo")[:3]
    )
    popular_labels = [item["libro__titulo"] for item in popular_books]
    popular_values = [item["total"] for item in popular_books]
    other_count = max(
        PrestamoDigital.objects.count() - sum(popular_values),
        0,
    )
    if other_count:
        popular_labels.append("Otros")
        popular_values.append(other_count)
    if not popular_labels:
        popular_labels = ["Sin préstamos"]
        popular_values = [1]

    month_rows = []
    for offset in range(3, -1, -1):
        month_index = today.year * 12 + today.month - 1 - offset
        year, month_zero_based = divmod(month_index, 12)
        month = month_zero_based + 1
        month_loans = PrestamoDigital.objects.filter(
            fecha_solicitud__year=year,
            fecha_solicitud__month=month,
        )
        total = month_loans.count()
        returned = PrestamoDigital.objects.filter(
            fecha_devolucion__year=year,
            fecha_devolucion__month=month,
        ).count()
        active_users = Usuario.objects.filter(
            estado=True,
            prestamos__fecha_solicitud__year=year,
            prestamos__fecha_solicitud__month=month,
        ).distinct().count()
        month_rows.append({
            "name": MONTH_NAMES[month - 1],
            "loans": total,
            "returns": returned,
            "active_users": active_users,
        })
        previous_count = month_rows[-2]["loans"] if len(month_rows) > 1 else 0
        month_rows[-1]["trend"] = (
            round((total - previous_count) * 100 / previous_count)
            if previous_count
            else 0
        )

    current_loans = PrestamoDigital.objects.filter(
        fecha_solicitud__year=today.year,
        fecha_solicitud__month=today.month,
    ).count()
    previous_month = today.month - 1 or 12
    previous_year = today.year if today.month > 1 else today.year - 1
    previous_loans = PrestamoDigital.objects.filter(
        fecha_solicitud__year=previous_year,
        fecha_solicitud__month=previous_month,
    ).count()
    trend = round((current_loans - previous_loans) * 100 / previous_loans) if previous_loans else 0

    books = LibroDigital.objects.order_by("titulo")
    context = {
        "active_page": "reports",
        "user_name": request.usuario.nombre_completo,
        "book_count": books.count(),
        "category_count": books.values("categoria").distinct().count(),
        "user_count": Usuario.objects.count(),
        "active_count": Usuario.objects.filter(estado=True).count(),
        "current_loans": current_loans,
        "current_month_name": MONTH_NAMES[today.month - 1],
        "current_year": today.year,
        "pending_count": PrestamoDigital.objects.filter(estado="Pendiente").count(),
        "trend": trend,
        "monthly_reports": month_rows,
        "books": books,
        "chart_data": {
            "month_labels": MONTH_NAMES,
            "month_values": [monthly_counts.get(month, 0) for month in range(1, 13)],
            "popular_labels": popular_labels,
            "popular_values": popular_values,
        },
    }
    return render(request, "reportes/generar_reportes.html", context)
