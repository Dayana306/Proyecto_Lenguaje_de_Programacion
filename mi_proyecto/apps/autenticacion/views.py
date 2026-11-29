# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Inicia y cierra sesiones verificando las credenciales del usuario.

from django.contrib.auth.hashers import check_password
from django.shortcuts import redirect, render

from apps.gestion_usuarios.models import Usuario
from .decorators import pagina_por_rol


def login(request):
    user_id = request.session.get("usuario_id")
    if user_id:
        usuario = Usuario.objects.filter(pk=user_id, estado=True).first()
        if usuario:
            return pagina_por_rol(usuario)

    error = ""
    email = ""
    if request.method == "POST":
        email = request.POST.get("correo", "").strip()
        password = request.POST.get("contrasena", "")
        usuario = Usuario.objects.filter(
            correo_electronico__iexact=email,
            estado=True,
        ).first()
        if usuario and check_password(password, usuario.contrasenia):
            request.session.cycle_key()
            request.session["usuario_id"] = usuario.pk
            return pagina_por_rol(usuario)
        error = "El correo o la contraseña no son correctos."

    return render(
        request,
        "autenticacion/login.html",
        {"error": error, "correo": email},
    )


def logout(request):
    if request.method == "POST":
        request.session.flush()
    return redirect("autenticacion:login")


def recuperar_clave(request):
    return render(request, "autenticacion/recuperar_clave.html")
