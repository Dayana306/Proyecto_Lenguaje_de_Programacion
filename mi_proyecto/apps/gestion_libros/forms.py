# Proyecto: BiblioSmart
# Autor: Franco Alvarez
# Descripcion: Valida los datos de libros y archivos adjuntos.

from pathlib import Path

from django import forms

from .models import LibroDigital


class LibroDigitalForm(forms.ModelForm):
    formato = forms.ChoiceField(
        choices=(("PDF", "PDF"), ("EPUB", "EPUB")),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Formato",
    )
    archivo = forms.FileField(
        required=False,
        label="Documento digital",
        widget=forms.ClearableFileInput(attrs={
            "class": "form-control",
            "accept": ".pdf,.epub",
            "data-document-name": "",
        }),
    )

    class Meta:
        model = LibroDigital
        fields = (
            "titulo",
            "autor",
            "categoria",
            "anio_publicacion",
            "formato",
            "cantidad_licencias",
            "editorial",
            "grado_destino",
            "descripcion",
        )
        labels = {
            "titulo": "Título",
            "autor": "Autor",
            "categoria": "Categoría",
            "anio_publicacion": "Año de publicación",
            "formato": "Formato",
            "cantidad_licencias": "Número de licencias",
            "editorial": "Editorial (opcional)",
            "grado_destino": "Grado destino (opcional)",
            "descripcion": "Descripción (opcional)",
        }
        widgets = {
            "titulo": forms.TextInput(attrs={"class": "form-control"}),
            "autor": forms.TextInput(attrs={"class": "form-control"}),
            "categoria": forms.TextInput(attrs={"class": "form-control"}),
            "anio_publicacion": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
            }),
            "cantidad_licencias": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
            }),
            "editorial": forms.TextInput(attrs={"class": "form-control"}),
            "grado_destino": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        archivo = cleaned_data.get("archivo")
        formato = cleaned_data.get("formato")

        if not archivo and not (self.instance and self.instance.pk):
            self.add_error("archivo", "Selecciona un documento PDF o EPUB.")
        elif archivo:
            extension = Path(archivo.name).suffix.lower()
            formatos_validos = {".pdf": "PDF", ".epub": "EPUB"}
            if extension not in formatos_validos:
                self.add_error("archivo", "El archivo debe ser PDF o EPUB.")
            elif formato and formatos_validos[extension] != formato:
                self.add_error(
                    "archivo",
                    "El formato del archivo debe coincidir con el formato seleccionado.",
                )

        return cleaned_data
