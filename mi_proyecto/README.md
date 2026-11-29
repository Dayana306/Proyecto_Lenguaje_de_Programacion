<!--
Proyecto: BiblioSmart
Autor: Franco Alvarez
Descripcion: Instrucciones para ejecutar la aplicación y cargar datos demo.
-->
# BiblioSmart

Aplicación Django con PostgreSQL, Bootstrap 5, CSS y JavaScript. Los libros,
usuarios, préstamos y materiales se consultan desde los modelos de Django.
El inicio de sesión usa las cuentas de la tabla `usuario`.

## Preparar y ejecutar

Desde esta carpeta, con Python 3 instalado:

```powershell
py -3.15 manage.py migrate
py -3.15 manage.py seed_demo_data
py -3.15 manage.py runserver
```

La conexión a PostgreSQL se configura en `config/settings.py`.
Visita `http://127.0.0.1:8000/`.

## Cuentas de demostración

El comando `seed_demo_data` crea las cuentas de ejemplo solo cuando aún no
existen. Las cuentas nuevas usan esta contraseña:

```text
Demo2026!
```

Ejemplos de correo para iniciar sesión:

- `camila.fernandez@demo.edu.pe` (Estudiante)
- `maria.rojas@demo.edu.pe` (Docente)
- `jorge.castillo@demo.edu.pe` (Bibliotecario)

Las contraseñas se guardan cifradas. Ejecutar nuevamente el comando no cambia
la contraseña de una cuenta ya existente.

## Secciones

- `/`: inicio de sesión.
- `/estudiante/`, `/docente/` y `/lectura/`: catálogo y lector.
- `/bibliotecario/`, `/bibliotecario/libros/`,
  `/bibliotecario/usuarios/` y `/bibliotecario/reportes/`: administración.

Las solicitudes de préstamo, aprobación y rechazo se guardan en PostgreSQL.
Los docentes pueden subir materiales y los usuarios pueden descargarlos.
Las búsquedas del catálogo quedan registradas en el historial del usuario.
Los reportes PDF y Excel se generan y almacenan usando el modelo existente.
El lector abre los libros PDF y EPUB guardados en la biblioteca. La recuperación
de contraseña permanece como simulación académica; los intentos fallidos de
inicio de sesión se bloquean temporalmente.

Los archivos de libros y materiales se guardan en `media/`. No se requieren
cambios de modelos ni migraciones para estas funciones. Bootstrap, Bootstrap
Icons, Google Fonts y Chart.js se cargan desde sus CDN.
