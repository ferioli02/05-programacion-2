"""Modelos de habitaciones: Comodidad y Habitacion."""

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

from .validaciones import validar_precio_positivo, validar_tamano_foto


class Comodidad(models.Model):
    """Algo que ofrece una habitación (wifi, lockers). Es la N:M del filtro del catálogo."""

    # Íconos de Bootstrap Icons que se pueden elegir (D-59). Con choices, Django
    # rechaza cualquier otro valor: nadie puede meter una clase CSS inventada.
    ICONOS = [
        ("bi-wifi", "Wifi"),
        ("bi-lock", "Candado (lockers)"),
        ("bi-droplet", "Agua (baño, ducha)"),
        ("bi-snow", "Frío (aire acondicionado)"),
        ("bi-thermometer-sun", "Calor (calefacción)"),
        ("bi-cup-hot", "Taza (desayuno, café)"),
        ("bi-tv", "Televisor"),
        ("bi-moon-stars", "Luna (descanso, blackout)"),
        ("bi-plug", "Enchufe"),
        ("bi-lamp", "Lámpara (luz de lectura)"),
        ("bi-door-open", "Puerta (balcón, salida)"),
        ("bi-building", "Edificios (vista a la ciudad)"),
        ("bi-tree", "Árbol (vista al parque)"),
        ("bi-laptop", "Computadora (escritorio)"),
        ("bi-safe", "Caja fuerte"),
        ("bi-star", "Estrella (premium)"),
        ("bi-house-heart", "Casa (hogareño)"),
        ("bi-check2-circle", "Tilde (genérico)"),
    ]

    nombre = models.CharField(max_length=50, unique=True)
    icono = models.CharField(
        "ícono", max_length=40, choices=ICONOS, blank=True,
        help_text="Se muestra al lado del nombre en el catálogo.",
    )

    class Meta:
        verbose_name = "comodidad"
        verbose_name_plural = "comodidades"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre}"

    def clean(self):
        """Quita espacios y evita repetidas sin distinguir mayúsculas (Wifi / WiFi)."""
        self.nombre = (self.nombre or "").strip()
        if not self.nombre:
            raise ValidationError({"nombre": "Escribí el nombre de la comodidad."})
        repetida = Comodidad.objects.filter(nombre__iexact=self.nombre).exclude(pk=self.pk)
        if repetida.exists():
            raise ValidationError({"nombre": "Ya existe esa comodidad."})

    @property
    def icono_o_generico(self):
        """El ícono elegido o un tilde si no se eligió ninguno."""
        return self.icono or "bi-check2"


class Habitacion(models.Model):
    """Recurso que se reserva: su capacidad limita las personas y su precio da el total."""

    # Etapa 1: un dormitorio compartido se alquila por cama o completo; una privada, solo completa.
    PRIVADA = "privada"
    COMPARTIDA = "compartida"
    TIPOS = [
        (PRIVADA, "Privada (se reserva completa)"),
        (COMPARTIDA, "Compartida (por cama o completa)"),
    ]

    numero = models.PositiveSmallIntegerField(
        "número", unique=True,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(999, "El número de habitación no puede superar 999."),
        ],
    )
    camas = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )
    # D-58: personas separadas de camas (una cama matrimonial = 1 cama y 2 personas).
    capacidad = models.PositiveSmallIntegerField(
        "capacidad (personas)", blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(24)],
        help_text="Cuántas personas entran. Una cama matrimonial suma 2. "
                  "Si lo dejás vacío, se toma una persona por cama.",
    )
    precio_noche = models.DecimalField(
        "precio por noche", max_digits=10, decimal_places=2,
        validators=[validar_precio_positivo],
        help_text="Precio de la habitación completa por noche.",
    )
    tipo = models.CharField(max_length=12, choices=TIPOS, default=PRIVADA)
    precio_cama = models.DecimalField(
        "precio por cama por noche", max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[validar_precio_positivo],
        help_text="Solo para las compartidas: lo que paga una persona por noche.",
    )
    solo_mujeres = models.BooleanField(
        "dormitorio solo para mujeres", default=False,
        help_text="Solo tiene sentido en las compartidas. Se avisa antes de reservar.",
    )
    descripcion = models.TextField(
        "descripción", blank=True,
        help_text="La primera línea es el título en el catálogo (por ejemplo: Dormitorio mixto con lockers).",
    )
    # D-57: foto propia. Si está vacía, el template muestra una foto de ejemplo.
    foto = models.ImageField(
        upload_to="habitaciones/", blank=True, validators=[validar_tamano_foto],
        help_text="JPG o PNG de hasta 3 MB. Si no subís una, se muestra una foto de ejemplo.",
    )
    comodidades = models.ManyToManyField(
        Comodidad, blank=True, related_name="habitaciones"
    )
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "habitación"
        verbose_name_plural = "habitaciones"
        ordering = ["numero"]

    def __str__(self):
        palabra = "cama" if self.camas == 1 else "camas"
        return f"Habitación {self.numero} ({self.camas} {palabra})"

    def clean(self):
        """Cada cama es para 1 o 2 personas: la capacidad tiene que estar entre camas y 2 × camas."""
        if not self.capacidad:
            self.capacidad = self.camas
        if self.camas and self.capacidad:
            if self.capacidad < self.camas:
                raise ValidationError({
                    "capacidad": f"Con {self.camas} camas entran por lo menos {self.camas} personas."
                })
            if self.capacidad > self.camas * 2:
                raise ValidationError({
                    "capacidad": f"Con {self.camas} camas entran como máximo {self.camas * 2} personas "
                                 "(cada cama es para 1 o 2)."
                })
        # Reglas de las compartidas: una persona por cama y un precio por cama cargado.
        if self.tipo == self.COMPARTIDA:
            errores = {}
            if self.camas and self.capacidad and self.capacidad != self.camas:
                errores["capacidad"] = "En una compartida es una persona por cama: la capacidad tiene que ser igual a las camas."
            if self.precio_cama is None:
                errores["precio_cama"] = "Cargá el precio por cama de la compartida."
            if errores:
                raise ValidationError(errores)
        elif self.solo_mujeres:
            raise ValidationError({"solo_mujeres": "Solo un dormitorio compartido puede ser solo para mujeres."})

    def save(self, *args, **kwargs):
        """Si no se cargó la capacidad, se asume una persona por cama (D-58)."""
        if not self.capacidad:
            self.capacidad = self.camas
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("habitaciones:detalle_habitacion", args=[self.pk])

    @property
    def titulo(self):
        """Primera línea de la descripción, o 'Habitación N' si no hay descripción."""
        lineas = (self.descripcion or "").strip().splitlines()
        return lineas[0].strip() if lineas else f"Habitación {self.numero}"

    @property
    def texto_descripcion(self):
        """La descripción sin la primera línea (que ya se muestra como título)."""
        lineas = (self.descripcion or "").strip().splitlines()
        return "\n".join(lineas[1:]).strip()

    @property
    def es_compartida(self):
        """True si se puede alquilar por cama."""
        return self.tipo == self.COMPARTIDA

    @property
    def precio_por_persona(self):
        """Precio por noche dividido entre la capacidad (solo para mostrar, no se guarda)."""
        return self.precio_noche / self.capacidad

    def dar_de_baja(self):
        """Baja lógica: sale del catálogo, las reservas existentes se conservan."""
        self.activo = False
        self.save()

    def reactivar(self):
        """Vuelve a dejar la habitación activa."""
        self.activo = True
        self.save()


class FotoHabitacion(models.Model):
    """Una foto de la galería de una habitación (etapa 3). El personal las carga y ordena desde el admin."""

    habitacion = models.ForeignKey(Habitacion, on_delete=models.CASCADE, related_name="fotos", verbose_name="habitación")
    imagen = models.ImageField(
        upload_to="habitaciones/fotos/", validators=[validar_tamano_foto],
        help_text="JPG o PNG de hasta 3 MB.",
    )
    orden = models.PositiveSmallIntegerField(default=0, help_text="La de número más bajo va primero (la foto grande).")
    texto_alternativo = models.CharField(
        max_length=150,
        help_text="Qué se ve en la foto, para quien no la puede ver. Ej.: Cuchetas de madera junto a la ventana.",
    )

    class Meta:
        verbose_name = "foto"
        verbose_name_plural = "fotos de la galería"
        ordering = ["orden", "pk"]

    def __str__(self):
        return f"Foto {self.orden} de la habitación {self.habitacion.numero}"
