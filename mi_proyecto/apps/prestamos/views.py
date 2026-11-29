# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Consulta las solicitudes de préstamo registradas.

from datetime import timedelta

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.autenticacion.decorators import requiere_roles
from apps.gestion_libros.models import LibroDigital
from apps.gestion_usuarios.models import Docente, Estudiante
from .models import PrestamoDigital


@requiere_roles("Estudiante")
def solicitar_prestamo(request, libro_id):
    if request.method != "POST":
        return redirect("catalogo:estudiante")

    libro = get_object_or_404(
        LibroDigital,
        pk=libro_id,
        estado=True,
        cantidad_licencias__gt=0,
    )
    existing_loan = PrestamoDigital.objects.filter(
        usuario=request.usuario,
        libro=libro,
        estado__in=["Pendiente", "Aprobado"],
    ).exists()
    if existing_loan:
        messages.info(request, "Ya tienes una solicitud activa para este libro.")
    else:
        PrestamoDigital.objects.create(
            usuario=request.usuario,
            libro=libro,
        )
        messages.success(request, "La solicitud de préstamo quedó registrada.")
    return redirect("catalogo:estudiante")


@requiere_roles("Bibliotecario")
def gestionar_prestamos(request):
    if request.method == "POST":
        loan_id = request.POST.get("prestamo_id")
        status = request.POST.get("estado")
        if status not in {"Aprobado", "Rechazado"}:
            messages.error(request, "La acción seleccionada no es válida.")
            return redirect("prestamos:gestionar")

        with transaction.atomic():
            loan = get_object_or_404(
                PrestamoDigital.objects.select_for_update(),
                pk=loan_id,
            )
            if loan.estado != "Pendiente":
                messages.error(request, "La solicitud ya no está pendiente.")
            else:
                loan.estado = status
                loan.bibliotecario = request.usuario
                if status == "Aprobado":
                    approved_at = timezone.now()
                    loan.fecha_aprobacion = approved_at
                    loan.fecha_expiracion = approved_at + timedelta(days=14)
                    loan.save(update_fields=(
                        "estado",
                        "bibliotecario",
                        "fecha_aprobacion",
                        "fecha_expiracion",
                    ))
                else:
                    loan.save(update_fields=("estado", "bibliotecario"))
                messages.success(request, f"El préstamo fue {status.lower()}.")
        return redirect("prestamos:gestionar")

    loans = PrestamoDigital.objects.select_related(
        "usuario",
        "libro",
    ).order_by("-fecha_solicitud")
    profiles = {
        profile.usuario_id: profile
        for profile in Estudiante.objects.filter(
            usuario_id__in=loans.values("usuario_id"),
        )
    }
    teachers = {
        profile.usuario_id: profile
        for profile in Docente.objects.filter(
            usuario_id__in=loans.values("usuario_id"),
        )
    }
    requests = []
    for loan in loans:
        student = profiles.get(loan.usuario_id)
        teacher = teachers.get(loan.usuario_id)
        role = loan.usuario.rol
        if student:
            role = f"Estudiante · {student.grado}"
        elif teacher:
            role = f"Docente · {teacher.area}"
        requests.append({
            "pk": loan.pk,
            "person": loan.usuario.nombre_completo,
            "role": role,
            "book": loan.libro.titulo,
            "date": loan.fecha_solicitud,
            "status": loan.estado,
        })

    month = timezone.localdate()
    pending_count = loans.filter(estado="Pendiente").count()
    context = {
        "requests": requests,
        "pending_count": pending_count,
        "approved_count": loans.filter(
            estado="Aprobado",
            fecha_aprobacion__year=month.year,
            fecha_aprobacion__month=month.month,
        ).count(),
        "rejected_count": loans.filter(estado="Rechazado").count(),
        "active_page": "loans",
        "user_name": request.usuario.nombre_completo,
        "nav_pending_count": pending_count,
    }
    return render(request, "prestamos/gestionar_prestamos.html", context)
