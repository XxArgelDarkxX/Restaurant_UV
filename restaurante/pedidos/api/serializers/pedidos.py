from decimal import Decimal
from datetime import datetime
import os

from django.conf import settings
from rest_framework import serializers
from restaurante.menu.models import ItemMenu
from restaurante.pedidos.models import Pedido, DetallePedido, Cupon, UsoSubsidioDiario
from restaurante.usuarios.models import BeneficioSubsidio


SERVICE_FEE = Decimal("2000.00")
CARGO_PARA_LLEVAR = Decimal("1000.00")
PRECIO_SUBSIDIADO = Decimal("2300.00")

# Horarios límite para subsidio
HORA_LIMITE_PARA_LLEVAR = 12  # 12:00 PM (mediodía)
HORA_LIMITE_EN_MESA = 15      # 3:00 PM (15:00)


def get_item_unit_price(item, tiene_subsidio=False, tiene_cupon=False):
    """
    Calcula el precio unitario de un item considerando subsidios y cupones.

    Lógica:
    1. Si tiene cupón válido → Precio = 0 (gratis)
    2. Si tiene subsidio Y NO es plato especial → 2,300 COP
    3. Si NO tiene subsidio ni cupón → Precio normal

    NOTA: El incremento para llevar ya NO se aplica aquí,
    sino como cargo de servicio adicional.
    """
    # Si tiene cupón, es gratis
    if tiene_cupon:
        return Decimal("0.00")

    # Si tiene subsidio y NO es plato especial: precio fijo $2,300
    if tiene_subsidio and item.categoria != "platos_especiales":
        return PRECIO_SUBSIDIADO

    # Precio normal
    return item.precio_base if item.precio_base is not None else Decimal("0.00")


def verificar_disponibilidad_subsidio(perfil_usuario, es_para_llevar=False):
    """
    Verifica si un usuario puede usar su subsidio en este momento.

    Validaciones:
    1. Usuario debe tener BeneficioSubsidio activo
    2. Debe ser el día de la semana asignado
    3. Debe estar dentro del horario permitido:
       - Para llevar: antes de las 12:00 PM
       - En mesa: antes de las 3:00 PM
    4. No debe haber usado el subsidio hoy

    Returns:
        (puede_usar: bool, mensaje: str, beneficio: BeneficioSubsidio|None)
    """
    if not perfil_usuario:
        return False, "Usuario no autenticado", None

    # Bloqueo por deuda: sin pago no puede usar subsidio
    if perfil_usuario.bloqueado_por_deuda or perfil_usuario.deuda_pendiente > 0:
        return (
            False,
            "Debes pagar tu deuda pendiente antes de volver a usar el subsidio",
            None,
        )

    # Obtener fecha y hora actual
    ahora = datetime.now()
    fecha_hoy = ahora.date()
    hora_actual = ahora.hour
    dia_semana_actual = ahora.weekday()  # 0=Lunes, ..., 6=Domingo

    # 1. Verificar si tiene beneficio activo para hoy
    try:
        beneficio = BeneficioSubsidio.objects.get(
            perfil=perfil_usuario,
            dia_semana=dia_semana_actual,
            activo=True,
            semestre_inicio__lte=fecha_hoy,
            semestre_fin__gte=fecha_hoy,
        )
    except BeneficioSubsidio.DoesNotExist:
        return False, "No tienes subsidio asignado para hoy", None

    # 2. Verificar horario
    hora_limite = HORA_LIMITE_PARA_LLEVAR if es_para_llevar else HORA_LIMITE_EN_MESA
    tipo_pedido = "para llevar" if es_para_llevar else "en mesa"

    if hora_actual >= hora_limite:
        return False, f"El horario de subsidio {tipo_pedido} ya venció (hasta las {hora_limite}:00)", None

    # 3. Verificar si ya usó el subsidio hoy
    uso_hoy = UsoSubsidioDiario.objects.filter(
        perfil=perfil_usuario,
        fecha=fecha_hoy
    ).exists()

    if uso_hoy:
        return False, "Ya usaste tu subsidio hoy", None

    return True, "Subsidio disponible", beneficio


class DetallePedidoSerializer(serializers.ModelSerializer):
    item_nombre = serializers.CharField(source="item.nombre", read_only=True)
    precio_unitario = serializers.SerializerMethodField()
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = DetallePedido
        fields = [
            "id",
            "item",
            "item_nombre",
            "cantidad",
            "precio_unitario",
            "subtotal",
        ]

    def get_precio_unitario(self, obj):
        pedido = obj.pedido
        tiene_cupon = bool(pedido.codigo_cupon)
        return get_item_unit_price(
            obj.item,
            tiene_subsidio=pedido.tiene_subsidio,
            tiene_cupon=tiene_cupon
        )

    def get_subtotal(self, obj):
        pedido = obj.pedido
        tiene_cupon = bool(pedido.codigo_cupon)
        precio_unitario = get_item_unit_price(
            obj.item,
            tiene_subsidio=pedido.tiene_subsidio,
            tiene_cupon=tiene_cupon
        )
        return precio_unitario * obj.cantidad


class DetallePedidoInputSerializer(serializers.Serializer):
    item = serializers.PrimaryKeyRelatedField(queryset=ItemMenu.objects.filter(disponible=True))
    cantidad = serializers.IntegerField(min_value=1, default=1)


class PedidoCreateSerializer(serializers.ModelSerializer):
    detalles = DetallePedidoInputSerializer(many=True)
    metodo_pago = serializers.ChoiceField(choices=Pedido.METODO_PAGO_CHOICES, default="efectivo")
    codigo_cupon = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = Pedido
        fields = [
            "cliente",
            "nombre_cliente",
            "correo_contacto",
            "telefono_contacto",
            "mesa",
            "es_para_llevar",
            "codigo_cupon",
            "metodo_pago",
            "detalles",
        ]

    def validate_codigo_cupon(self, value):
        """Valida que el cupón exista y sea válido"""
        if not value:
            return value

        try:
            cupon = Cupon.objects.get(codigo=value)
            es_valido, mensaje = cupon.es_valido()
            if not es_valido:
                raise serializers.ValidationError(mensaje)
            return value
        except Cupon.DoesNotExist:
            raise serializers.ValidationError("Cupón no encontrado")

    def validate_detalles(self, value):
        if not value:
            raise serializers.ValidationError("Debes enviar al menos un item en el pedido.")
        return value

    def validate(self, attrs):
        """Validaciones a nivel de todo el pedido"""
        request = self.context.get("request")
        cliente = attrs.get("cliente")

        if attrs.get("metodo_pago") != "efectivo":
            raise serializers.ValidationError({
                "metodo_pago": "Por ahora solo está habilitado el pago en efectivo."
            })

        if request and request.user and request.user.is_authenticated and not cliente:
            try:
                cliente = request.user.perfilusuario
                attrs["cliente"] = cliente
            except Exception:
                cliente = None

        if cliente and (cliente.bloqueado_por_deuda or cliente.deuda_pendiente > 0):
            if cliente.es_estudiante:
                mensaje = "Tienes una deuda pendiente. Debes pagarla antes de volver a usar el subsidio o hacer nuevos pedidos."
            else:
                mensaje = "Tienes una deuda pendiente. Debes pagarla antes de poder hacer nuevos pedidos."
            raise serializers.ValidationError({"cliente": mensaje})

        # Si es para llevar, no puede tener mesa
        if attrs.get("es_para_llevar") and attrs.get("mesa"):
            raise serializers.ValidationError({
                "mesa": "No puedes asignar mesa a un pedido para llevar"
            })

        return attrs

    def _calculate_totals(self, detalles_data, tiene_subsidio=False, es_para_llevar=False, codigo_cupon=""):
        """
        Calcula subtotal, servicio y total considerando subsidios y cupones.

        NUEVA LÓGICA:
        - Para llevar: Cargo de servicio de $1,000 (no se aumenta precio de items)
        - Subsidio: Precio fijo $2,300 por item (excepto platos especiales)
        - Cupón: Gratis (total = $0)
        """
        tiene_cupon = bool(codigo_cupon)
        subtotal = Decimal("0.00")

        for detalle in detalles_data:
            item = detalle["item"]
            cantidad = detalle["cantidad"]
            precio_unitario = get_item_unit_price(item, tiene_subsidio, tiene_cupon)
            subtotal += precio_unitario * cantidad

        # Calcular cargo de servicio
        if tiene_cupon:
            # Si tiene cupón, todo es gratis (sin servicio)
            servicio = Decimal("0.00")
        elif tiene_subsidio:
            # Si tiene subsidio, el cargo depende de si es para llevar
            if es_para_llevar:
                servicio = CARGO_PARA_LLEVAR
            else:
                servicio = Decimal("0.00")
        else:
            # Usuario regular: cargo de servicio normal
            servicio = SERVICE_FEE

        total = subtotal + servicio
        return subtotal, servicio, total

    def create(self, validated_data):
        detalles_data = validated_data.pop("detalles")
        codigo_cupon = validated_data.get("codigo_cupon", "")
        es_para_llevar = validated_data.get("es_para_llevar", False)
        cliente = validated_data.get("cliente")

        # VERIFICACIÓN AUTOMÁTICA DE SUBSIDIO
        tiene_subsidio = False
        if cliente and not codigo_cupon:  # Solo verificar subsidio si no hay cupón
            puede_usar, mensaje, beneficio = verificar_disponibilidad_subsidio(cliente, es_para_llevar)
            tiene_subsidio = puede_usar

        # Guardar estado de subsidio en validated_data
        validated_data['tiene_subsidio'] = tiene_subsidio

        _, _, total = self._calculate_totals(detalles_data, tiene_subsidio, es_para_llevar, codigo_cupon)

        pedido = Pedido.objects.create(precio_total=total, **validated_data)

        for detalle in detalles_data:
            DetallePedido.objects.create(pedido=pedido, **detalle)

        # Si se usó un cupón, marcarlo como usado
        if codigo_cupon:
            try:
                cupon = Cupon.objects.get(codigo=codigo_cupon)
                cupon.marcar_como_usado(pedido)
            except Cupon.DoesNotExist:
                pass

        # Si se usó subsidio, registrar el uso diario
        if tiene_subsidio and cliente:
            UsoSubsidioDiario.objects.create(
                perfil=cliente,
                pedido=pedido,
                dia_semana=datetime.now().weekday()
            )

        return pedido


class PedidoSerializer(serializers.ModelSerializer):
    detalles = DetallePedidoSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    servicio = serializers.SerializerMethodField()
    total = serializers.DecimalField(source="precio_total", max_digits=10, decimal_places=2, read_only=True)
    mesa_numero = serializers.SerializerMethodField()
    pago_activo = serializers.SerializerMethodField()

    class Meta:
        model = Pedido
        fields = [
            "id",
            "cliente",
            "nombre_cliente",
            "correo_contacto",
            "telefono_contacto",
            "mesa",
            "mesa_numero",
            "es_para_llevar",
            "tiene_subsidio",
            "codigo_cupon",
            "metodo_pago",
            "estado",
            "pago_activo",
            "fecha_creacion",
            "precio_total",
            "subtotal",
            "servicio",
            "total",
            "detalles",
        ]

    def get_subtotal(self, obj):
        tiene_cupon = bool(obj.codigo_cupon)
        subtotal = Decimal("0.00")
        detalles = obj.detalles.select_related("item").all()
        for detalle in detalles:
            precio_unitario = get_item_unit_price(
                detalle.item,
                tiene_subsidio=obj.tiene_subsidio,
                tiene_cupon=tiene_cupon
            )
            subtotal += precio_unitario * detalle.cantidad
        return subtotal

    def get_servicio(self, obj):
        """
        Calcula el cargo de servicio según el tipo de pedido.

        - Cupón: Sin cargo
        - Subsidiado para llevar: $1,000
        - Subsidiado en mesa: Sin cargo
        - Regular: $2,000
        """
        if obj.codigo_cupon:
            return Decimal("0.00")

        if obj.tiene_subsidio:
            if obj.es_para_llevar:
                return CARGO_PARA_LLEVAR
            else:
                return Decimal("0.00")

        return SERVICE_FEE

    def get_mesa_numero(self, obj):
        if obj.mesa_id:
            return obj.mesa.numero
        return None

    def get_pago_activo(self, obj):
        return obj.metodo_pago == "efectivo" and obj.estado != "pagado"


class CuponCreateSerializer(serializers.Serializer):
    """
    Serializer para crear cupones desde sistemas externos.
    Solo acepta los parámetros opcionales necesarios.
    """
    dias_validez = serializers.IntegerField(default=30, required=False, help_text="Días de validez del cupón (default: 30)")
    origen_sistema = serializers.CharField(max_length=100, required=False, allow_blank=True, help_text="Nombre del sistema que genera el cupón")
    usuario_externo_id = serializers.CharField(max_length=100, required=False, allow_blank=True, help_text="ID del usuario en el sistema externo")

    def create(self, validated_data):
        """Este serializer no crea objetos, solo valida los parámetros"""
        return Cupon.crear_cupon(**validated_data)


class CuponResponseSerializer(serializers.ModelSerializer):
    """Serializer para responder con datos del cupón creado"""
    url_redireccion = serializers.SerializerMethodField()

    class Meta:
        model = Cupon
        fields = [
            "codigo",
            "fecha_expiracion",
            "url_redireccion",
        ]

    def get_url_redireccion(self, obj):
        """
        Genera la URL de redirección al menú usando la URL del frontend.
        Se obtiene desde la variable de entorno FRONTEND_URL.
        """
        frontend_url = os.getenv(
            "FRONTEND_URL",
            "http://localhost:8081"  # Default para desarrollo local
        )
        return f"{frontend_url}/menu?cupon={obj.codigo}"

