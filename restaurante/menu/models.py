from django.db import models

class MenuDia(models.Model):
    fecha = models.DateField(unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self):
        return f"Menu {self.fecha}"

class ItemMenu(models.Model):
    CATEGORIA_CHOICES = [
        ("proteinas", "Proteinas"),
        ("sopa", "Sopa"),
        ("principios", "Principios"),
        ("platos_especiales", "Platos Especiales"),
        ("economicos", "Economicos"),
    ]

    menu = models.ForeignKey(MenuDia, on_delete=models.CASCADE)
    nombre = models.CharField(max_length=100)
    categoria = models.CharField(max_length=30, choices=CATEGORIA_CHOICES)
    precio_base = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    imagen_url = models.URLField(blank=True)
    disponible = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.categoria})"
