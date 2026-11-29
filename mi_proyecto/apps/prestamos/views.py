# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Consulta las solicitudes de préstamo registradas.

from django.shortcuts import render
from django.utils import timezone

from apps.autenticacion.decorators import requiere_roles
from apps.gestion_usuarios.models import Docente, Estudiante
from .models import PrestamoDigital


@requiere_roles("Bibliotecario")
def gestionar_prestamos(request):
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
    context = {
        "requests": requests,
        "pending_count": loans.filter(estado="Pendiente").count(),
        "approved_count": loans.filter(
            estado="Aprobado",
            fecha_aprobacion__year=month.year,
            fecha_aprobacion__month=month.month,
        ).count(),
        "rejected_count": loans.filter(estado="Rechazado").count(),
        "active_page": "loans",
        "user_name": request.usuario.nombre_completo,
    }
    return render(request, "prestamos/gestionar_prestamos.html", context)
