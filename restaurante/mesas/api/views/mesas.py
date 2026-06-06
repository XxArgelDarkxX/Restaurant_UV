from rest_framework import viewsets
from restaurante.mesas.models import Mesa
from restaurante.mesas.api.serializers.mesas import MesaSerializer


class MesaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Mesa.objects.filter(activa=True)
    serializer_class = MesaSerializer
