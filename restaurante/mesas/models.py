from django.db import models

class Mesa(models.Model):
    numero = models.PositiveIntegerField(unique=True)
    codigo_qr = models.CharField(max_length=200, unique=True)
    activa = models.BooleanField(default=True)

    def __str__(self):
        return f"Mesa {self.numero}"
