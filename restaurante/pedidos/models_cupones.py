from django.db import models
import uuid
from datetime import datetime, timedelta


class Cupon(models.Model):
    """
    Modelo de cupones para comidas gratis.
    Se genera desde un sistema externo (otro proyecto del usuario)
    """
    codigo = models.CharField(max_length=50, unique=True, db_index=True)
    activo = models.BooleanField(default=True)
    usado = models.BooleanField(default=False)

    # Información del cupón
    tipo = models.CharField(
        max_length=20,
        choices=[
            ("almuerzo_gratis", "Almuerzo Gratis"),
        ],
        default="almuerzo_gratis",
    )

    # Fechas de validez
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_expiracion = models.DateTimeField()
    fecha_uso = models.DateTimeField(null=True, blank=True)

    # Relación con pedido (cuando se usa)
    pedido = models.OneToOneField(
        "Pedido",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="cupon_aplicado"
    )

    # Metadata
    origen_sistema = models.CharField(max_length=100, blank=True, help_text="Sistema externo que generó el cupón")
    usuario_externo_id = models.CharField(max_length=100, blank=True, help_text="ID del usuario en el sistema externo")

    class Meta:
        ordering = ["-fecha_creacion"]
        verbose_name = "Cupón"
        verbose_name_plural = "Cupones"

    def __str__(self):
        return f"Cupón {self.codigo} ({'Usado' if self.usado else 'Disponible'})"

    def es_valido(self):
        """Verifica si el cupón es válido para usar"""
        if not self.activo:
            return False, "Cupón inactivo"
        if self.usado:
            return False, "Cupón ya utilizado"
        if datetime.now().astimezone() > self.fecha_expiracion.astimezone():
            return False, "Cupón expirado"
        return True, "Cupón válido"

    def marcar_como_usado(self, pedido):
        """Marca el cupón como usado y lo asocia a un pedido"""
        self.usado = True
        self.fecha_uso = datetime.now()
        self.pedido = pedido
        self.save(update_fields=["usado", "fecha_uso", "pedido"])

    @staticmethod
    def generar_codigo_unico():
        """Genera un código único para el cupón"""
        return f"UV-{uuid.uuid4().hex[:12].upper()}"

    @classmethod
    def crear_cupon(cls, dias_validez=30, origen_sistema="", usuario_externo_id=""):
        """Crea un nuevo cupón con validez de N días"""
        codigo = cls.generar_codigo_unico()
        fecha_expiracion = datetime.now() + timedelta(days=dias_validez)

        return cls.objects.create(
            codigo=codigo,
            fecha_expiracion=fecha_expiracion,
            origen_sistema=origen_sistema,
            usuario_externo_id=usuario_externo_id,
        )
