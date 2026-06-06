from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from restaurante.pagos.models import Pago
from restaurante.pedidos.models import Pedido
from restaurante.pagos.api.serializers.pagos import PagoSerializer


class PagoViewSet(viewsets.ModelViewSet):
    queryset = Pago.objects.all()
    serializer_class = PagoSerializer

    @action(detail=False, methods=["post"])
    def confirmar(self, request):
        """Confirma un pago y actualiza el estado del pedido"""
        pedido_id = request.data.get("pedido_id")
        metodo = request.data.get("metodo")

        try:
            pedido = Pedido.objects.get(id=pedido_id)
        except Pedido.DoesNotExist:
            return Response(
                {"detail": "Pedido no encontrado"},
                status=status.HTTP_404_NOT_FOUND
            )

        pago = Pago.objects.create(
            pedido=pedido,
            metodo=metodo,
            confirmado=True,
            fecha_pago=timezone.now()
        )

        pedido.estado = "pagado"
        pedido.save()

        serializer = self.get_serializer(pago)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
