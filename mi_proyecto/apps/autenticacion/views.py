# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Inicia y cierra sesiones verificando las credenciales del usuario.

from django.contrib.auth.hashers import check_password
from django.core.cache import cache
from django.shortcuts import redirect, render

from apps.gestion_usuarios.models import Usuario
from .decorators import pagina_por_rol


MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60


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
        client_ip = request.META.get("REMOTE_ADDR", "")
        attempts_key = f"login-attempts:{client_ip}:{email.casefold()}"
        attempts = cache.get(attempts_key, 0)
        if attempts >= MAX_LOGIN_ATTEMPTS:
            error = "Demasiados intentos fallidos. Inténtalo de nuevo en 15 minutos."
            return render(
                request,
                "autenticacion/login.html",
                {"error": error, "correo": email},
                status=429,
            )

        usuario = Usuario.objects.filter(
            correo_electronico__iexact=email,
            estado=True,
        ).first()
        if usuario and check_password(password, usuario.contrasenia):
            cache.delete(attempts_key)
            request.session.cycle_key()
            request.session["usuario_id"] = usuario.pk
            return pagina_por_rol(usuario)
        if cache.add(
            attempts_key,
            1,
            timeout=LOGIN_LOCKOUT_SECONDS,
        ):
            attempts = 1
        else:
            try:
                attempts = cache.incr(attempts_key)
            except ValueError:
                cache.set(attempts_key, 1, timeout=LOGIN_LOCKOUT_SECONDS)
                attempts = 1
        error = "El correo o la contraseña no son correctos."
        if attempts >= MAX_LOGIN_ATTEMPTS:
            error = "Demasiados intentos fallidos. Inténtalo de nuevo en 15 minutos."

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
