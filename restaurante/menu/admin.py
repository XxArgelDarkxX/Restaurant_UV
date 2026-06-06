from django.contrib import admin
from .models import MenuDia, ItemMenu


@admin.register(MenuDia)
class MenuDiaAdmin(admin.ModelAdmin):
    list_display = ("fecha", "activo")
    list_filter = ("activo",)
    date_hierarchy = "fecha"


@admin.register(ItemMenu)
class ItemMenuAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "categoria",
        "precio_base",
        "disponible",
        "menu",
    )

    list_filter = ("categoria", "disponible")

    search_fields = ("nombre",)

    list_editable = ("disponible",)
