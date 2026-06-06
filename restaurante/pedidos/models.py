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


class Pedido(models.Model):
    ESTADO_CHOICES = [
        ("pendiente", "Pendiente"),
        ("en_cocina", "En cocina"),
        ("entregado", "Entregado"),
        ("pagado", "Pagado"),
    ]

    METODO_PAGO_CHOICES = [
        ("pse", "PSE"),
        ("tarjeta", "Tarjeta"),
        ("efectivo", "Efectivo"),
    ]

    cliente = models.ForeignKey(
        "usuarios.PerfilUsuario",
        null=True, blank=True,
        on_delete=models.SET_NULL
    )

    nombre_cliente = models.CharField(max_length=100)
    correo_contacto = models.EmailField()
    telefono_contacto = models.CharField(max_length=20)

    mesa = models.ForeignKey(
        "mesas.Mesa",
        null=True, blank=True,
        on_delete=models.SET_NULL
    )

    es_para_llevar = models.BooleanField(default=False)
    precio_total = models.DecimalField(max_digits=10, decimal_places=2)
    tiene_subsidio = models.BooleanField(default=False)
    codigo_cupon = models.CharField(max_length=50, blank=True, help_text="Código del cupón aplicado")
    metodo_pago = models.CharField(
        max_length=20,
        choices=METODO_PAGO_CHOICES,
        default="efectivo",
    )

    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="pendiente")
    fecha_creacion = models.DateTimeField(auto_now_add=True)

class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="detalles")
    item = models.ForeignKey("menu.ItemMenu", on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)


class UsoSubsidioDiario(models.Model):
    """
    Rastrea el uso diario del subsidio por usuario.
    Un usuario subsidiado solo puede usar su subsidio 1 vez por día,
    en el día de la semana que le corresponde.
    """
    perfil = models.ForeignKey('usuarios.PerfilUsuario', on_delete=models.CASCADE)
    pedido = models.OneToOneField(Pedido, on_delete=models.CASCADE)
    fecha = models.DateField(auto_now_add=True)
    dia_semana = models.IntegerField()  # 0=Lunes, 1=Martes, ..., 5=Sábado
    hora_pedido = models.TimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Uso de subsidio diario"
        verbose_name_plural = "Usos de subsidio diario"
        constraints = [
            models.UniqueConstraint(
                fields=['perfil', 'fecha'],
                name='uq_uso_subsidio_perfil_fecha'
            )
        ]

    def __str__(self):
        return f"{self.perfil.user.username} - {self.fecha}"

