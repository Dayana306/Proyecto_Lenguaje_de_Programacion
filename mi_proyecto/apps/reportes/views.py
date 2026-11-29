import base64
import binascii
import io
import unicodedata
import zipfile
from datetime import date
from xml.sax.saxutils import escape

from django.contrib import messages
from django.db.models import Count
from django.db.models.functions import ExtractMonth
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.autenticacion.decorators import requiere_roles
from apps.gestion_libros.models import LibroDigital
from apps.gestion_usuarios.models import Usuario
from apps.prestamos.models import PrestamoDigital
from .models import ReporteEstadistico


MONTH_NAMES = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
]


def _pdf_bytes(lines):
    normalized = [
        unicodedata.normalize("NFKD", str(line))
        .encode("ascii", "ignore")
        .decode("ascii")
        .replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")[:110]
        for line in lines
    ]
    page_lines = [normalized[index:index + 34] for index in range(0, len(normalized), 34)] or [[]]
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [" + b" ".join(
            f"{3 + index * 2} 0 R".encode("ascii")
            for index in range(len(page_lines))
        ) + f"] /Count {len(page_lines)} >>".encode("ascii"),
    ]
    for index, chunk in enumerate(page_lines):
        page_id = 3 + index * 2
        content_id = page_id + 1
        commands = ["BT", "/F1 14 Tf", "50 750 Td"]
        for line_number, line in enumerate(chunk):
            if line_number:
                commands.append("0 -20 Td")
            if line_number == 1:
                commands.append("/F1 9 Tf")
            commands.append(f"({line}) Tj")
        commands.append("ET")
        stream = "\n".join(commands).encode("ascii")
        objects.extend([
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 {3 + len(page_lines) * 2} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii"),
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream",
        ])
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF".encode("ascii")
    )
    return bytes(pdf)


def _xlsx_bytes(rows):
    def column_name(number):
        result = ""
        while number:
            number, remainder = divmod(number - 1, 26)
            result = chr(65 + remainder) + result
        return result

    xml_rows = []
    for row_index, row in enumerate(rows, start=1):
        cells = []
        for column_index, value in enumerate(row, start=1):
            reference = f"{column_name(column_index)}{row_index}"
            if isinstance(value, (int, float)):
                cells.append(f'<c r="{reference}"><v>{value}</v></c>')
            else:
                cells.append(
                    f'<c r="{reference}" t="inlineStr"><is><t xml:space="preserve">'
                    f'{escape(str(value))}</t></is></c>'
                )
        xml_rows.append(f'<row r="{row_index}">{"".join(cells)}</row>')

    worksheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(xml_rows)}</sheetData></worksheet>'
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Préstamos" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '</Types>'
    )
    package_relationships = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook_relationships = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '</Relationships>'
    )
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as workbook_zip:
        workbook_zip.writestr("[Content_Types].xml", content_types)
        workbook_zip.writestr("_rels/.rels", package_relationships)
        workbook_zip.writestr("xl/workbook.xml", workbook)
        workbook_zip.writestr("xl/_rels/workbook.xml.rels", workbook_relationships)
        workbook_zip.writestr("xl/worksheets/sheet1.xml", worksheet)
    return output.getvalue()


def _report_rows(start_date, end_date):
    loans = PrestamoDigital.objects.all()
    if start_date:
        loans = loans.filter(fecha_solicitud__date__gte=start_date)
    if end_date:
        loans = loans.filter(fecha_solicitud__date__lte=end_date)

    if not start_date and not end_date:
        today = timezone.localdate()
        start_date = date(today.year, 1, 1)
        end_date = today
    if not start_date:
        start_date = date(end_date.year, 1, 1)
    if not end_date:
        end_date = timezone.localdate()

    month_rows = []
    current = date(start_date.year, start_date.month, 1)
    while current <= end_date:
        month_loans = loans.filter(
            fecha_solicitud__year=current.year,
            fecha_solicitud__month=current.month,
        )
        returned = PrestamoDigital.objects.filter(
            fecha_devolucion__date__gte=start_date,
            fecha_devolucion__date__lte=end_date,
            fecha_devolucion__year=current.year,
            fecha_devolucion__month=current.month,
        )
        month_rows.append([
            f"{MONTH_NAMES[current.month - 1]} {current.year}",
            month_loans.count(),
            returned.count(),
            month_loans.filter(usuario__estado=True).values("usuario").distinct().count(),
        ])
        current = date(
            current.year + (current.month == 12),
            current.month % 12 + 1,
            1,
        )
    return month_rows


@requiere_roles("Bibliotecario")
def generar_reportes(request):
    today = timezone.localdate()
    default_start = date(today.year, 1, 1)
    default_end = today
    if request.method == "POST":
        formato = request.POST.get("formato", "")
        try:
            start_date = date.fromisoformat(request.POST.get("periodo_inicio", ""))
            end_date = date.fromisoformat(request.POST.get("periodo_fin", ""))
        except ValueError:
            messages.error(request, "Selecciona un período válido para el reporte.")
            return redirect("reportes:generar")
        if start_date > end_date:
            messages.error(request, "La fecha inicial no puede ser posterior a la fecha final.")
            return redirect("reportes:generar")
        if formato not in {"PDF", "EXCEL"}:
            messages.error(request, "Selecciona PDF o Excel para generar el reporte.")
            return redirect("reportes:generar")

        report_rows = _report_rows(start_date, end_date)
        headings = ["Mes", "Préstamos", "Devoluciones", "Usuarios activos"]
        table_rows = [headings, *report_rows]
        report_lines = [
            "BiblioSmart - Reporte de actividad",
            f"Periodo: {start_date.isoformat()} a {end_date.isoformat()}",
            "",
            " | ".join(headings),
            *(" | ".join(str(value) for value in row) for row in report_rows),
        ]
        if formato == "PDF":
            content = _pdf_bytes(report_lines)
        else:
            content = _xlsx_bytes(table_rows)
        report = ReporteEstadistico.objects.create(
            usuario=request.usuario,
            tipo="Resumen de préstamos",
            periodo_inicio=start_date,
            periodo_fin=end_date,
            formato=formato,
            contenido=base64.b64encode(content).decode("ascii"),
        )
        messages.success(request, "El reporte se generó y quedó guardado.")
        return redirect(f"{reverse('reportes:generar')}?generado={report.pk}")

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
    pending_count = PrestamoDigital.objects.filter(estado="Pendiente").count()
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
        "pending_count": pending_count,
        "nav_pending_count": pending_count,
        "trend": trend,
        "monthly_reports": month_rows,
        "saved_reports": ReporteEstadistico.objects.filter(
            usuario=request.usuario
        ).order_by("-fecha_generacion")[:10],
        "generated_report": ReporteEstadistico.objects.filter(
            usuario=request.usuario,
            pk=request.GET.get("generado"),
        ).first() if request.GET.get("generado") else None,
        "books": books,
        "chart_data": {
            "month_labels": MONTH_NAMES,
            "month_values": [monthly_counts.get(month, 0) for month in range(1, 13)],
            "popular_labels": popular_labels,
            "popular_values": popular_values,
        },
        "default_period_start": default_start,
        "default_period_end": default_end,
    }
    return render(request, "reportes/generar_reportes.html", context)


@requiere_roles("Bibliotecario")
def descargar_reporte(request, pk):
    report = get_object_or_404(
        ReporteEstadistico,
        pk=pk,
        usuario=request.usuario,
    )
    if not report.contenido:
        raise Http404("El reporte guardado no contiene un archivo.")
    try:
        content = base64.b64decode(report.contenido, validate=True)
    except (ValueError, binascii.Error) as error:
        raise Http404("El archivo del reporte guardado no es válido.") from error
    extension, content_type = (
        ("pdf", "application/pdf")
        if report.formato == "PDF"
        else (
            "xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    )
    return FileResponse(
        io.BytesIO(content),
        as_attachment=True,
        filename=f"bibliosmart-reporte-{report.pk}.{extension}",
        content_type=content_type,
    )
