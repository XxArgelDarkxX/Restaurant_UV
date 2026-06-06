import re
import unicodedata
from pathlib import Path

from django.conf import settings
from rest_framework import serializers
from restaurante.menu.models import MenuDia, ItemMenu


def _normalize_dish_name_for_image(dish_name):
    """
    Normaliza nombre de platillo a kebab-case eliminando acentos.
    Ej: "Albóndigas" -> "albondigas"
    Ej: "Chuleta de Cerdo" -> "chuleta-de-cerdo"
    """
    if not dish_name:
        return ""

    # Normalizar Unicode para remover acentos
    normalized = unicodedata.normalize('NFKD', str(dish_name))
    # Eliminar chars acentuados
    normalized = normalized.encode('ascii', 'ignore').decode('ascii')
    # Lowercase
    normalized = normalized.strip().lower()
    # Remover caracteres especiales excepto espacios
    normalized = re.sub(r'[^a-z0-9\s]', '', normalized)
    # Reemplazar espacios con guiones
    normalized = re.sub(r'\s+', '-', normalized)
    # Limpiar guiones al inicio/final
    normalized = normalized.strip('-')
    return normalized


def _find_image_for_dish(dish_name):
    """
    Busca imagen en restaurante/menu/static/menu/ matcheada por nombre.
    Retorna ruta relativa (/static/menu/...) si existe, o vacio si no.
    """
    normalized_name = _normalize_dish_name_for_image(dish_name)
    if not normalized_name:
        return ""

    # Buscar en el directorio source de la app (donde están los archivos)
    app_static_dir = Path(settings.BASE_DIR) / 'restaurante' / 'menu' / 'static' / 'menu'

    if not app_static_dir.exists():
        return ""

    for ext in ['.jpg', '.jpeg', '.png', '.webp', '.svg']:
        image_file = app_static_dir / f"{normalized_name}{ext}"
        if image_file.exists():
            return f"/static/menu/{normalized_name}{ext}"

    return ""


class ItemMenuSerializer(serializers.ModelSerializer):
    imagen = serializers.SerializerMethodField()
    precio_visible = serializers.SerializerMethodField()

    class Meta:
        model = ItemMenu
        fields = [
            "id",
            "menu",
            "nombre",
            "categoria",
            "precio_base",
            "precio_visible",
            "imagen_url",
            "imagen",
            "disponible",
        ]

    def get_imagen(self, obj):
        request = self.context.get("request")

        # Primero intenta encontrar imagen matcheada por nombre del platillo
        found_image = _find_image_for_dish(obj.nombre)
        if found_image:
            # Retornar URL absoluta si hay request, sino relativa
            if request:
                return request.build_absolute_uri(found_image)
            return found_image

        # Si existe imagen_url guardada (ruta local), usarla
        if obj.imagen_url:
            raw_path = str(obj.imagen_url).strip()
            is_local_static = raw_path.startswith("/static/") or raw_path.startswith("static/")
            is_local_media = raw_path.startswith("/media/") or raw_path.startswith("media/")
            if is_local_static or is_local_media:
                if not raw_path.startswith("/"):
                    raw_path = f"/{raw_path}"
                if request:
                    return request.build_absolute_uri(raw_path)
                return raw_path

        # Fallback a imagen por defecto
        default_path = "/static/menu/default-food.svg"
        if request:
            return request.build_absolute_uri(default_path)
        return default_path

    def get_precio_visible(self, obj):
        return obj.precio_base


class MenuDiaSerializer(serializers.ModelSerializer):
    items = ItemMenuSerializer(
        source="itemmenu_set", many=True, read_only=True
    )

    class Meta:
        model = MenuDia
        fields = ["id", "fecha", "activo", "items"]
