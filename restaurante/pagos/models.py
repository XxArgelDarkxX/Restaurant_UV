from django.db import models

class Pago(models.Model):
    METODO_CHOICES = [
        ("nequi", "Nequi"),
        ("efectivo", "Efectivo"),
    ]

    pedido = models.OneToOneField("pedidos.Pedido", on_delete=models.CASCADE)
    metodo = models.CharField(max_length=20, choices=METODO_CHOICES)
    confirmado = models.BooleanField(default=False)
    fecha_pago = models.DateTimeField(null=True, blank=True)

