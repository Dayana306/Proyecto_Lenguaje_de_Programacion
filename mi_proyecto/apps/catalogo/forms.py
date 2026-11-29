from pathlib import Path

from django import forms

from .models import Material


class MaterialForm(forms.ModelForm):
    archivo = forms.FileField(
        label="Archivo",
        widget=forms.ClearableFileInput(attrs={
            "class": "form-control",
            "accept": ".pdf,.epub,.ppt,.pptx,.doc,.docx",
        }),
    )

    class Meta:
        model = Material
        fields = ("nombre", "descripcion", "area", "grado_destino")
        labels = {
            "nombre": "Nombre del material",
            "descripcion": "Descripción",
            "area": "Curso o área",
            "grado_destino": "Grado destino",
        }
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "area": forms.TextInput(attrs={"class": "form-control"}),
            "grado_destino": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_archivo(self):
        archivo = self.cleaned_data["archivo"]
        allowed_extensions = {".pdf", ".epub", ".ppt", ".pptx", ".doc", ".docx"}
        extension = Path(archivo.name).suffix.lower()
        if extension not in allowed_extensions:
            raise forms.ValidationError(
                "Selecciona un archivo PDF, EPUB, PPT, PPTX, DOC o DOCX."
            )
        return archivo
