# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Protege las páginas según la sesión y el rol del usuario.

from functools import wraps

from django.shortcuts import redirect

from apps.gestion_usuarios.models import Usuario


def pagina_por_rol(usuario):
    destinos = {
        "Estudiante": "catalogo:estudiante",
        "Docente": "catalogo:docente",
        "Bibliotecario": "prestamos:gestionar",
    }
    return redirect(destinos[usuario.rol])


def requiere_roles(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            user_id = request.session.get("usuario_id")
            if not user_id:
                return redirect("autenticacion:login")

            try:
                usuario = Usuario.objects.get(pk=user_id, estado=True)
            except Usuario.DoesNotExist:
                request.session.flush()
                return redirect("autenticacion:login")

            if roles and usuario.rol not in roles:
                return pagina_por_rol(usuario)

            request.usuario = usuario
            return view(request, *args, **kwargs)

        return wrapped
    return decorator
