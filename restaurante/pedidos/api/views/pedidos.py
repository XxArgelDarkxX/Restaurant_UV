from decimal import Decimal
from datetime import time

from rest_framework import viewsets, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from restaurante.menu.models import ItemMenu
from restaurante.pedidos.models import Pedido, Cupon
from restaurante.pagos.models import Pago
from restaurante.pedidos.api.serializers.pedidos import (
    PedidoCreateSerializer,
    PedidoSerializer,
    CuponCreateSerializer,
    CuponResponseSerializer,
    SERVICE_FEE,
    CARGO_PARA_LLEVAR,
    PRECIO_SUBSIDIADO,
    get_item_unit_price,
    verificar_disponibilidad_subsidio,
)


class PedidoViewSet(viewsets.ModelViewSet):
    queryset = Pedido.objects.all()
    serializer_class = PedidoSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in {"create", "resumen", "cocina", "crear_cupon", "validar_cupon"}:
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "create":
            return PedidoCreateSerializer
        return PedidoSerializer

    @action(detail=False, methods=["POST"], permission_classes=[AllowAny])
    def resumen(self, request):
        """
        Endpoint para calcular el resumen de un pedido antes de confirmar.

        NUEVA LÓGICA:
        - Verifica automáticamente si el usuario tiene subsidio disponible
        - Para llevar: cargo de servicio de $1,000 (subsidiados) o $2,000 (regulares)
        - Subsidio: precio fijo $2,300 por item (excepto platos especiales)
        - Validación de horario y uso diario
        """
        detalles = request.data.get("detalles", [])
        es_para_llevar = request.data.get("es_para_llevar", False)
        codigo_cupon = request.data.get("codigo_cupon", "")
        mesa_id = request.data.get("mesa", None)

        if not detalles:
            return Response(
                {"detail": "Debes enviar al menos un item para calcular el resumen."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # VERIFICACIÓN AUTOMÁTICA DE SUBSIDIO
        tiene_subsidio = False
        mensaje_subsidio = ""
        info_subsidio = {}

        # Obtener perfil del usuario si está autenticado
        perfil_usuario = None
        if request.user and request.user.is_authenticated:
            try:
                perfil_usuario = request.user.perfilusuario
            except:
                pass

        # Validar cupón si se proporciona
        cupon_valido = False
        mensaje_cupon = ""
        if codigo_cupon:
            try:
                cupon = Cupon.objects.get(codigo=codigo_cupon)
                es_valido, mensaje = cupon.es_valido()
                if es_valido:
                    cupon_valido = True
                    mensaje_cupon = "Cupón válido: Comida gratis aplicada ✓"
                else:
                    return Response(
                        {"detail": f"Cupón inválido: {mensaje}"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            except Cupon.DoesNotExist:
                return Response(
                    {"detail": "Cupón no encontrado"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Verificar subsidio solo si NO hay cupón
        if not cupon_valido and perfil_usuario:
            puede_usar, mensaje, beneficio = verificar_disponibilidad_subsidio(
                perfil_usuario,
                es_para_llevar
            )
            tiene_subsidio = puede_usar

            if puede_usar:
                tipo_pedido = "para llevar" if es_para_llevar else "en el restaurante"
                mensaje_subsidio = f"✓ Subsidio disponible ({tipo_pedido})"
                info_subsidio = {
                    "activo": True,
                    "precio_por_item": PRECIO_SUBSIDIADO,
                    "cargo_para_llevar": CARGO_PARA_LLEVAR if es_para_llevar else Decimal("0.00"),
                    "nota": "El subsidio no aplica a platos especiales"
                }
            else:
                mensaje_subsidio = mensaje
                info_subsidio = {
                    "activo": False,
                    "razon": mensaje
                }

        # Obtener items
        item_ids = [d.get("item") for d in detalles if d.get("item")]
        items_map = {
            item.id: item
            for item in ItemMenu.objects.filter(id__in=item_ids, disponible=True)
        }

        line_items = []
        subtotal = Decimal("0.00")
        tiene_plato_especial = False

        for detalle in detalles:
            item_id = detalle.get("item")
            cantidad = int(detalle.get("cantidad") or 1)
            if cantidad < 1:
                cantidad = 1

            item = items_map.get(item_id)
            if not item:
                continue

            # Verificar si es plato especial
            if item.categoria == "platos_especiales":
                tiene_plato_especial = True

            # Obtener precio unitario considerando subsidio/cupón
            unit_price = get_item_unit_price(item, tiene_subsidio, cupon_valido)
            line_total = unit_price * cantidad
            subtotal += line_total

            line_items.append(
                {
                    "item": item.id,
                    "nombre": item.nombre,
                    "categoria": item.categoria,
                    "cantidad": cantidad,
                    "precio_unitario": unit_price,
                    "precio_original": item.precio_base,
                    "total_linea": line_total,
                }
            )

        # Advertencia si tiene subsidio pero pidió plato especial
        advertencias = []
        if tiene_subsidio and tiene_plato_especial:
            advertencias.append("Los platos especiales no aplican para subsidio y se cobran a precio regular.")

        # Calcular cargo de servicio
        if cupon_valido:
            servicio = Decimal("0.00")
        elif tiene_subsidio:
            if es_para_llevar:
                servicio = CARGO_PARA_LLEVAR
            else:
                servicio = Decimal("0.00")
        else:
            servicio = SERVICE_FEE

        total = subtotal + servicio

        return Response(
            {
                "items": line_items,
                "subtotal": subtotal,
                "servicio": servicio,
                "total": total,
                "tiene_subsidio": tiene_subsidio,
                "mensaje_subsidio": mensaje_subsidio,
                "info_subsidio": info_subsidio,
                "es_para_llevar": es_para_llevar,
                "mesa": mesa_id,
                "cupon_aplicado": cupon_valido,
                "mensaje_cupon": mensaje_cupon,
                "advertencias": advertencias,
                "metodos_pago": [
                    {"value": "efectivo", "label": "Efectivo"},
                ],
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["GET"], permission_classes=[AllowAny])
    def cocina(self, request):
        """Obtiene pedidos pendientes y en cocina"""
        pedidos = Pedido.objects.filter(
            estado__in=["pendiente", "en_cocina"]
        ).order_by("fecha_creacion")
        serializer = self.get_serializer(pedidos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["GET"], permission_classes=[IsAuthenticated])
    def mis_pedidos(self, request):
        """Historial de pedidos del usuario autenticado."""
        try:
            perfil = request.user.perfilusuario
        except Exception:
            return Response([], status=status.HTTP_200_OK)

        pedidos = Pedido.objects.filter(cliente=perfil).order_by("-fecha_creacion")
        serializer = self.get_serializer(pedidos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["GET"], permission_classes=[IsAuthenticated])
    def cocina_tablero(self, request):
        """Pedidos para cocina en orden de llegada."""
        if not request.user.is_staff:
            return Response({"detail": "No autorizado"}, status=status.HTTP_403_FORBIDDEN)

        pedidos = Pedido.objects.filter(estado__in=["pendiente", "en_cocina"]).order_by("fecha_creacion")
        serializer = self.get_serializer(pedidos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def marcar_listo(self, request, pk=None):
        """Marca pedido como listo para entrega (estado entregado)."""
        if not request.user.is_staff:
            return Response({"detail": "No autorizado"}, status=status.HTTP_403_FORBIDDEN)

        pedido = self.get_object()
        if pedido.estado == "pagado":
            return Response({"detail": "El pedido ya está pagado"}, status=status.HTTP_400_BAD_REQUEST)

        pedido.estado = "entregado"
        pedido.save(update_fields=["estado"])
        return Response({"detail": "Pedido marcado como listo"}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["GET"], permission_classes=[IsAuthenticated])
    def caja_tablero(self, request):
        """Pedidos en efectivo pendientes de pago para caja."""
        if not request.user.is_staff:
            return Response({"detail": "No autorizado"}, status=status.HTTP_403_FORBIDDEN)

        pedidos = Pedido.objects.filter(
            metodo_pago="efectivo",
            estado="entregado",
            codigo_cupon="",
        ).order_by("fecha_creacion")

        search = (request.query_params.get("search") or "").strip()
        if search:
            pedidos = pedidos.filter(nombre_cliente__icontains=search)

        serializer = self.get_serializer(pedidos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def confirmar_pago(self, request, pk=None):
        """Confirma pago en efectivo y libera bloqueo por deuda si aplica."""
        if not request.user.is_staff:
            return Response({"detail": "No autorizado"}, status=status.HTTP_403_FORBIDDEN)

        pedido = self.get_object()

        if pedido.metodo_pago != "efectivo":
            return Response({"detail": "Este endpoint solo aplica para efectivo"}, status=status.HTTP_400_BAD_REQUEST)

        if pedido.codigo_cupon:
            return Response({"detail": "Los pedidos con cupón no pasan por caja"}, status=status.HTTP_400_BAD_REQUEST)

        if pedido.estado != "entregado":
            return Response(
                {"detail": "El pedido debe estar marcado como entregado/listo antes de pasar por caja"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if pedido.estado == "pagado":
            return Response({"detail": "El pedido ya está pagado"}, status=status.HTTP_200_OK)

        pago, _ = Pago.objects.get_or_create(
            pedido=pedido,
            defaults={
                "metodo": "efectivo",
                "confirmado": True,
                "fecha_pago": timezone.now(),
            },
        )

        if not pago.confirmado:
            pago.confirmado = True
            pago.fecha_pago = timezone.now()
            pago.metodo = "efectivo"
            pago.save(update_fields=["confirmado", "fecha_pago", "metodo"])

        pedido.estado = "pagado"
        pedido.save(update_fields=["estado"])

        if pedido.cliente:
            cliente = pedido.cliente
            if cliente.deuda_pendiente > 0:
                nueva_deuda = max(Decimal("0.00"), cliente.deuda_pendiente - pedido.precio_total)
                cliente.deuda_pendiente = nueva_deuda
                cliente.bloqueado_por_deuda = nueva_deuda > 0
                cliente.save(update_fields=["deuda_pendiente", "bloqueado_por_deuda"])

        return Response({"detail": "Pago confirmado"}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["POST"], permission_classes=[IsAuthenticated])
    def cierre_jornada(self, request):
        """A las 4PM agrega deuda a usuarios con pedidos en efectivo no pagados."""
        if not request.user.is_staff:
            return Response({"detail": "No autorizado"}, status=status.HTTP_403_FORBIDDEN)

        ahora = timezone.localtime()
        force = bool(request.data.get("force", False))

        if not force and ahora.time() < time(16, 0):
            return Response(
                {"detail": "El cierre de jornada solo se puede ejecutar desde las 4:00 PM"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pedidos_impagos = Pedido.objects.filter(
            metodo_pago="efectivo",
            fecha_creacion__date=ahora.date(),
        ).exclude(estado="pagado")

        afectados = 0
        for pedido in pedidos_impagos.select_related("cliente"):
            if not pedido.cliente:
                continue
            perfil = pedido.cliente
            perfil.deuda_pendiente = (perfil.deuda_pendiente or Decimal("0.00")) + pedido.precio_total
            perfil.bloqueado_por_deuda = True
            perfil.save(update_fields=["deuda_pendiente", "bloqueado_por_deuda"])
            afectados += 1

        return Response(
            {
                "detail": "Cierre de jornada ejecutado",
                "pedidos_con_deuda": afectados,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=["POST"], permission_classes=[AllowAny])
    def validar_cupon(self, request):
        """
        Valida si un código de cupón es válido.
        POST /api/pedidos/validar_cupon/
        Body: {"codigo": "UV-ABC123"}
        """
        codigo = request.data.get("codigo", "")

        if not codigo:
            return Response(
                {"valido": False, "mensaje": "Debes proporcionar un código de cupón"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            cupon = Cupon.objects.get(codigo=codigo)
            es_valido, mensaje = cupon.es_valido()

            if es_valido:
                return Response({
                    "valido": True,
                    "mensaje": "Cupón válido: ¡Comida gratis!",
                    "tipo": cupon.tipo,
                    "fecha_expiracion": cupon.fecha_expiracion,
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    "valido": False,
                    "mensaje": mensaje,
                }, status=status.HTTP_400_BAD_REQUEST)

        except Cupon.DoesNotExist:
            return Response({
                "valido": False,
                "mensaje": "Cupón no encontrado",
            }, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=["POST"], permission_classes=[AllowAny])
    def crear_cupon(self, request):
        """
        Endpoint público para crear cupones desde sistemas externos.
        POST /api/pedidos/crear_cupon/

        Body (todos los campos son opcionales):
        {
            "dias_validez": 30,
            "origen_sistema": "sistema_puntos",
            "usuario_externo_id": "user123"
        }
        """
        serializer = CuponCreateSerializer(data=request.data)

        if serializer.is_valid():
            cupon = serializer.save()
            response_serializer = CuponResponseSerializer(cupon)
            return Response(
                {
                    **response_serializer.data,
                    "mensaje": "Cupón creado exitosamente"
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {"error": "Datos inválidos", "details": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
