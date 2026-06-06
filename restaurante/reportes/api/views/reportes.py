from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum
from restaurante.reportes.models import VentaHistorica
from restaurante.reportes.api.serializers.reportes import VentaHistoricaSerializer


class ReporteViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = VentaHistorica.objects.all()
    serializer_class = VentaHistoricaSerializer

    @action(detail=False, methods=["get"])
    def ventas(self, request):
        """Obtiene el total de ventas"""
        total = VentaHistorica.objects.aggregate(
            total=Sum("monto")
        )
        return Response(total, status=status.HTTP_200_OK)
