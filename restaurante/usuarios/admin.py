from django.contrib import admin
from .models import PerfilUsuario, BeneficioSubsidio


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "telefono",
        "es_estudiante",
        "codigo_estudiante",
    )

    list_filter = (
        "es_estudiante",
    )

    search_fields = (
        "user__email",
        "user__username",
        "telefono",
        "codigo_estudiante",
    )


@admin.register(BeneficioSubsidio)
class BeneficioSubsidioAdmin(admin.ModelAdmin):
    list_display = (
        "perfil",
        "dia_semana",
        "activo",
        "semestre_inicio",
        "semestre_fin",
    )
    list_filter = ("dia_semana", "activo", "semestre_inicio")
