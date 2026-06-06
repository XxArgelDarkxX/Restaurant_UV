from django.contrib import admin
from rangefilter.filters import DateRangeFilter

from .models import Pedido, DetallePedido, Cupon


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "tipo",
        "activo",
        "usado",
        "fecha_creacion",
        "fecha_expiracion",
        "origen_sistema",
    )

    list_filter = (
        "activo",
        "usado",
        "tipo",
        ("fecha_creacion", DateRangeFilter),
        ("fecha_expiracion", DateRangeFilter),
    )

    search_fields = (
        "codigo",
        "usuario_externo_id",
        "origen_sistema",
    )

    readonly_fields = (
        "fecha_creacion",
        "fecha_uso",
        "pedido",
    )

    ordering = ("-fecha_creacion",)


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    readonly_fields = ("item", "cantidad")


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "nombre_cliente",
        "mesa",
        "es_para_llevar",
        "estado",
        "precio_total",
        "fecha_creacion",
    )

    list_filter = (
        "estado",
        "es_para_llevar",
        "tiene_subsidio",
        ("fecha_creacion", DateRangeFilter),
    )

    search_fields = (
        "nombre_cliente",
        "correo_contacto",
        "telefono_contacto",
        "id",
    )

    ordering = ("-fecha_creacion",)

    readonly_fields = (
        "fecha_creacion",
        "precio_total",
    )

    inlines = [DetallePedidoInline]

    actions = [
        "marcar_entregado",
        "marcar_pagado",
    ]

    def marcar_entregado(self, request, queryset):
        queryset.update(estado="entregado")
        self.message_user(request, "Pedidos marcados como entregados.")

    marcar_entregado.short_description = "Marcar como entregado"

    def marcar_pagado(self, request, queryset):
        queryset.update(estado="pagado")
        self.message_user(request, "Pedidos marcados como pagados.")

    marcar_pagado.short_description = "Marcar como pagado"
