"""Formularios de habitaciones (clases de Bootstrap en Meta.widgets, D-40)."""

from django import forms

from .models import Comodidad, Habitacion


class HabitacionForm(forms.ModelForm):
    """Alta y edición de habitaciones (con foto: el template usa enctype multipart)."""

    class Meta:
        model = Habitacion
        fields = ["numero", "descripcion", "camas", "capacidad", "precio_noche", "foto", "comodidades"]
        widgets = {
            "numero": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "descripcion": forms.Textarea(attrs={
                "class": "form-control", "rows": 3,
                "placeholder": "Dormitorio mixto con lockers\nLuminoso, con cuchetas de madera y ventana al patio.",
            }),
            "camas": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 12}),
            "capacidad": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 24}),
            "precio_noche": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "foto": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "comodidades": forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
        }


class ComodidadForm(forms.ModelForm):
    """Alta y edición de comodidades."""

    class Meta:
        model = Comodidad
        fields = ["nombre", "icono"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "icono": forms.Select(attrs={"class": "form-select"}),
        }


class FiltroCatalogoForm(forms.Form):
    """Filtros GET del catálogo público: comodidad y cantidad de personas."""

    comodidad = forms.ModelChoiceField(
        queryset=Comodidad.objects.all(), required=False, empty_label="Todas",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    personas = forms.IntegerField(
        required=False, min_value=1, max_value=24,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 24}),
    )
