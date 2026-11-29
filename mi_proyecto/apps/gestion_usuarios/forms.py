# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Valida los datos de usuario y sus perfiles según el rol.

from django import forms

from .models import Estudiante, Usuario


class UsuarioForm(forms.ModelForm):
    contrasenia = forms.CharField(
        required=False,
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "autocomplete": "new-password",
        }),
    )
    codigo = forms.CharField(
        required=False,
        label="Código de estudiante",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    grado = forms.CharField(
        required=False,
        label="Grado",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    seccion = forms.CharField(
        required=False,
        label="Sección",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    area = forms.CharField(
        required=False,
        label="Área docente",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = Usuario
        fields = ("nombre_completo", "correo_electronico", "rol")
        labels = {
            "nombre_completo": "Nombre completo",
            "correo_electronico": "Correo electrónico",
            "rol": "Rol",
        }
        widgets = {
            "nombre_completo": forms.TextInput(attrs={"class": "form-control"}),
            "correo_electronico": forms.EmailInput(attrs={"class": "form-control"}),
            "rol": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["contrasenia"].required = not bool(self.instance.pk)
        if self.instance.pk:
            student = Estudiante.objects.filter(usuario=self.instance).first()
            teacher = self.instance.docente if hasattr(self.instance, "docente") else None
            if student:
                self.initial.update({
                    "codigo": student.codigo,
                    "grado": student.grado,
                    "seccion": student.seccion,
                })
            if teacher:
                self.initial["area"] = teacher.area

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("rol")

        if cleaned_data.get("contrasenia") and len(cleaned_data["contrasenia"]) < 8:
            self.add_error(
                "contrasenia",
                "La contraseña debe tener al menos 8 caracteres.",
            )

        if role == "Estudiante":
            for field in ("codigo", "grado", "seccion"):
                if not cleaned_data.get(field):
                    self.add_error(field, "Este campo es obligatorio para estudiantes.")
            codigo = cleaned_data.get("codigo")
            if codigo:
                existing = Estudiante.objects.filter(codigo=codigo)
                if self.instance.pk:
                    existing = existing.exclude(usuario=self.instance)
                if existing.exists():
                    self.add_error("codigo", "Ya existe un estudiante con este código.")
        elif role == "Docente" and not cleaned_data.get("area"):
            self.add_error("area", "El área es obligatoria para docentes.")

        return cleaned_data
