from django.contrib import admin
from .models import Pago


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ("pedido", "metodo", "confirmado", "fecha_pago")
    list_filter = ("metodo", "confirmado")
    search_fields = ("pedido__nombre_cliente",)
    readonly_fields = ("fecha_pago",)
