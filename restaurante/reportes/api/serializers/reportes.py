from rest_framework import serializers
from restaurante.reportes.models import VentaHistorica


class VentaHistoricaSerializer(serializers.ModelSerializer):
    class Meta:
        model = VentaHistorica
        fields = "__all__"
