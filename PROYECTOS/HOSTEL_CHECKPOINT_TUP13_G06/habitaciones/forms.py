"""Formularios de habitaciones (clases de Bootstrap en Meta.widgets, D-40)."""

from django import forms
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from .models import Comodidad, Habitacion


class HabitacionForm(forms.ModelForm):
    """Alta y edición de habitaciones (con foto: el template usa enctype multipart)."""

    class Meta:
        model = Habitacion
        fields = ["numero", "descripcion", "tipo", "camas", "capacidad", "precio_noche", "precio_cama",
                  "solo_mujeres", "foto", "comodidades"]
        widgets = {
            "numero": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "descripcion": forms.Textarea(attrs={
                "class": "form-control", "rows": 3,
                "placeholder": "Dormitorio mixto con lockers\nLuminoso, con cuchetas de madera y ventana al patio.",
            }),
            "camas": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 12}),
            "capacidad": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 24}),
            "tipo": forms.Select(attrs={"class": "form-select"}),
            "precio_noche": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "precio_cama": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "solo_mujeres": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "foto": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "comodidades": forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tipo"].required = False  # si no se elige, queda privada

    def clean_tipo(self):
        return self.cleaned_data.get("tipo") or Habitacion.PRIVADA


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
        queryset=Comodidad.objects.all(), required=False, label=_("Comodidad"), empty_label=_("Todas"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    personas = forms.IntegerField(
        required=False, min_value=1, max_value=24, label=_("Personas"),
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 24}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Las comodidades de ejemplo tienen traducción en locale/; las nuevas se ven como se cargaron.
        self.fields["comodidad"].label_from_instance = lambda comodidad: gettext(comodidad.nombre)
