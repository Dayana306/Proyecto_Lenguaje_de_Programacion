# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Registra, consulta, actualiza y elimina usuarios.

from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from apps.autenticacion.decorators import requiere_roles
from .forms import UsuarioForm
from .models import Docente, Estudiante, Usuario


def _usuarios_context(form=None, error_message=None):
    users = list(Usuario.objects.all().order_by("nombre_completo"))
    user_ids = [user.pk for user in users]
    students = {
        student.usuario_id: student
        for student in Estudiante.objects.filter(usuario_id__in=user_ids)
    }
    teachers = {
        teacher.usuario_id: teacher
        for teacher in Docente.objects.filter(usuario_id__in=user_ids)
    }

    records = []
    for user in users:
        student = students.get(user.pk)
        teacher = teachers.get(user.pk)
        records.append({
            "pk": user.pk,
            "name": user.nombre_completo,
            "email": user.correo_electronico,
            "code": student.codigo if student else teacher.area if teacher else "—",
            "role": user.rol,
            "status": "Activo" if user.estado else "Suspendido",
            "date": user.fecha_registro,
            "grade": student.grado if student else "",
            "section": student.seccion if student else "",
            "area": teacher.area if teacher else "",
        })

    return {
        "users": records,
        "form": form or UsuarioForm(),
        "user_count": len(users),
        "active_count": sum(user.estado for user in users),
        "teacher_count": sum(user.rol == "Docente" for user in users),
        "active_page": "users",
        "user_name": "Bibliotecario",
        "error_message": error_message,
    }


def _save_role_profile(user, form):
    role = form.cleaned_data["rol"]
    student = Estudiante.objects.filter(usuario=user).first()
    teacher = Docente.objects.filter(usuario=user).first()

    if role == "Estudiante":
        if teacher:
            teacher.delete()
        Estudiante.objects.update_or_create(
            usuario=user,
            defaults={
                "codigo": form.cleaned_data["codigo"],
                "grado": form.cleaned_data["grado"],
                "seccion": form.cleaned_data["seccion"],
            },
        )
    elif role == "Docente":
        if student:
            student.delete()
        Docente.objects.update_or_create(
            usuario=user,
            defaults={"area": form.cleaned_data["area"]},
        )
    else:
        if student:
            student.delete()
        if teacher:
            teacher.delete()


@requiere_roles("Bibliotecario")
def gestionar_usuarios(request):
    user_id = request.POST.get("id_usuario") if request.method == "POST" else None
    user = get_object_or_404(Usuario, pk=user_id) if user_id else None

    if request.method == "POST":
        form = UsuarioForm(request.POST, instance=user)
        if form.is_valid():
            try:
                with transaction.atomic():
                    saved_user = form.save(commit=False)
                    password = form.cleaned_data.get("contrasenia")
                    if password:
                        saved_user.contrasenia = make_password(password)
                    saved_user.save()
                    _save_role_profile(saved_user, form)
            except ProtectedError:
                form.add_error(
                    None,
                    "No se puede cambiar el rol porque este docente tiene materiales asociados.",
                )
            else:
                return redirect("gestion_usuarios:gestionar")
    else:
        form = UsuarioForm(instance=user)

    context = _usuarios_context(form=form)
    context["editing_user"] = user
    return render(request, "gestion_usuarios/gestionar_usuarios.html", context)


@requiere_roles("Bibliotecario")
def cambiar_estado(request, pk):
    if request.method == "POST":
        user = get_object_or_404(Usuario, pk=pk)
        user.estado = not user.estado
        user.save(update_fields=["estado"])
    return redirect("gestion_usuarios:gestionar")


@requiere_roles("Bibliotecario")
def eliminar_usuario(request, pk):
    if request.method == "POST":
        user = get_object_or_404(Usuario, pk=pk)
        try:
            user.delete()
        except ProtectedError:
            context = _usuarios_context(
                error_message="No se puede eliminar el usuario porque tiene préstamos o materiales asociados.",
            )
            return render(
                request,
                "gestion_usuarios/gestionar_usuarios.html",
                context,
                status=409,
            )
    return redirect("gestion_usuarios:gestionar")
