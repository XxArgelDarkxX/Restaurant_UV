import re
import unicodedata
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from restaurante.menu.api.serializers.menu import MenuDiaSerializer
from restaurante.menu.models import ItemMenu, MenuDia

try:
    import pytesseract
except Exception:  # pragma: no cover
    pytesseract = None

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None


CATEGORY_ALIASES = {
    "proteinas": ["proteinas", "proteina", "proteinas:", "proteina:"],
    "sopa": ["sopa", "sopas", "caldo", "caldos", "sopa:"],
    "principios": ["principios", "principio", "principios:", "principio:"],
    "platos_especiales": [
        "platos especiales",
        "plato especial",
        "especiales",
        "especial",
    ],
    "economicos": ["economicos", "economico", "economicos:", "economico:"],
}

IGNORED_TEXT_TOKENS = [
    "restaurante uv",
    "nuestro menu del dia",
    "nuestro menu",
    "visitanos",
    "direccion",
    "domicilio",
    "telefono",
    "celular",
    "whatsapp",
]


CATEGORY_BASE_PRICES = {
    "sopa": Decimal("9000"),
    "principios": Decimal("7000"),
    "proteinas": Decimal("16000"),
    "economicos": Decimal("12000"),
    "platos_especiales": Decimal("21000"),
}

KEYWORD_ADJUSTMENTS = [
    ("bandeja paisa", Decimal("6000")),
    ("tilapia", Decimal("4000")),
    ("pescado", Decimal("3500")),
    ("chuleta", Decimal("2500")),
    ("chicharron", Decimal("2000")),
    ("bbq", Decimal("1500")),
    ("sancocho", Decimal("2000")),
    ("frijol", Decimal("1000")),
    ("pastas", Decimal("1500")),
]


def _normalize_text(text):
    normalized = unicodedata.normalize("NFKD", str(text or ""))
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", ascii_text).strip().lower()


def _detect_category(line):
    normalized = _normalize_text(line)
    for category, aliases in CATEGORY_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                return category
    return None


def _extract_price(raw_line):
    price_match = re.search(r"\$?\s*(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)", raw_line)
    if not price_match:
        return None

    token = price_match.group(1).replace(".", "").replace(",", ".")
    try:
        parsed = Decimal(token)
        if parsed < Decimal("1000") or parsed > Decimal("200000"):
            return None
        return parsed.quantize(Decimal("1"))
    except Exception:
        return None


def _round_to_500(value):
    value = Decimal(value)
    return (value / Decimal("500")).quantize(Decimal("1")) * Decimal("500")


def _estimate_item_price(category, dish_name):
    base = CATEGORY_BASE_PRICES.get(category, Decimal("12000"))
    name = _normalize_text(dish_name)
    adjustment = Decimal("0")

    for keyword, delta in KEYWORD_ADJUSTMENTS:
        if keyword in name:
            adjustment += delta

    estimated = base + adjustment
    if estimated < Decimal("6000"):
        estimated = Decimal("6000")
    if estimated > Decimal("35000"):
        estimated = Decimal("35000")

    return _round_to_500(estimated)


def _resolve_item_price(parsed_price, category, dish_name):
    if parsed_price is not None:
        # OCR válido: se conserva, pero se redondea para mantener consistencia comercial.
        if parsed_price >= Decimal("6000"):
            return _round_to_500(parsed_price)

    return _estimate_item_price(category, dish_name)


def _clean_item_name(raw_line):
    line = re.sub(r"^\s*\d+[\)\.-]?\s*", "", raw_line)
    line = re.sub(r"\$?\s*\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?", "", line)
    line = re.sub(r"\s+", " ", line).strip(" -:\t")
    return line


def _is_ignored_line(line):
    normalized = _normalize_text(line)
    if len(normalized) < 2:
        return True
    return any(token in normalized for token in IGNORED_TEXT_TOKENS)


def _parse_items_by_category(raw_text):
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    current_category = None
    collected = []
    seen = set()

    for original_line in lines:
        if _is_ignored_line(original_line):
            continue

        detected = _detect_category(original_line)
        if detected:
            current_category = detected
            possible_item = re.split(r":", original_line, maxsplit=1)
            if len(possible_item) == 2:
                candidate = _clean_item_name(possible_item[1])
                if candidate:
                    key = (current_category, _normalize_text(candidate))
                    if key not in seen:
                        seen.add(key)
                        collected.append(
                            {
                                "categoria": current_category,
                                "nombre": candidate,
                                "precio_base": _extract_price(possible_item[1]),
                            }
                        )
            continue

        if not current_category:
            continue

        parts = [p.strip() for p in re.split(r";|\|", original_line) if p.strip()]
        if not parts:
            continue

        for part in parts:
            candidate = _clean_item_name(part)
            if not candidate:
                continue
            key = (current_category, _normalize_text(candidate))
            if key in seen:
                continue
            seen.add(key)
            collected.append(
                {
                    "categoria": current_category,
                    "nombre": candidate,
                    "precio_base": _extract_price(part),
                }
            )

    return collected


class MenuDiaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MenuDia.objects.all().prefetch_related("itemmenu_set")
    serializer_class = MenuDiaSerializer

    def get_queryset(self):
        # Para clientes anónimos: solo menús publicados
        if not self.request.user.is_authenticated or not self.request.user.is_staff:
            return MenuDia.objects.filter(activo=True).prefetch_related("itemmenu_set")
        # Para admin: todos los menús (publicados y borradores)
        return MenuDia.objects.all().prefetch_related("itemmenu_set")

    def get_permissions(self):
        if self.action == "import_image" or self.action == "publish":
            return [IsAuthenticated(), IsAdminUser()]
        return [AllowAny()]

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated, IsAdminUser])
    def draft(self, request):
        """
        Devuelve el menú más reciente en estado borrador (activo=False)
        para que el admin pueda revisar antes de publicar.
        """
        menu = MenuDia.objects.filter(activo=False).order_by("-fecha").first()
        if not menu:
            return Response({"detail": "No hay menú pendiente de revisión."}, status=404)
        data = self.get_serializer(menu).data
        return Response(data)

    @action(detail=False, methods=["get"], permission_classes=[AllowAny])
    def latest(self, request):
        menu = self.get_queryset().order_by("-fecha").first()
        if not menu:
            return Response({"detail": "No hay menu activo cargado."}, status=404)
        data = self.get_serializer(menu).data
        return Response(data)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[IsAuthenticated, IsAdminUser],
        parser_classes=[MultiPartParser],
        url_path="import-image",
    )
    def import_image(self, request):
        image_file = request.FILES.get("image")
        if not image_file:
            return Response({"detail": "Debes adjuntar una imagen."}, status=400)

        if Image is None or pytesseract is None:
            return Response(
                {
                    "detail": (
                        "OCR no disponible. Instala pillow y pytesseract, "
                        "y asegura que Tesseract OCR este instalado en el sistema."
                    )
                },
                status=500,
            )

        try:
            image = Image.open(image_file).convert("RGB")
            raw_text = pytesseract.image_to_string(image, lang="spa")
        except Exception as exc:
            return Response({"detail": f"No se pudo procesar la imagen: {exc}"}, status=400)

        parsed_items = _parse_items_by_category(raw_text)
        if not parsed_items:
            return Response(
                {
                    "detail": (
                        "No se detectaron items validos. Verifica que la carta tenga "
                        "encabezados de categoria: proteinas, sopa, principios, "
                        "platos especiales, economicos."
                    )
                },
                status=400,
            )

        today = timezone.localdate()
        with transaction.atomic():
            menu = MenuDia.objects.filter(fecha=today, activo=False).first()
            if not menu:
                menu = MenuDia.objects.create(fecha=today, activo=False)
            ItemMenu.objects.filter(menu=menu).delete()

            bulk = []
            for item in parsed_items:
                price = _resolve_item_price(
                    item["precio_base"],
                    item["categoria"],
                    item["nombre"],
                )

                bulk.append(
                    ItemMenu(
                        menu=menu,
                        nombre=item["nombre"][:100],
                        categoria=item["categoria"],
                        precio_base=price,
                        imagen_url="",
                    )
                )
            ItemMenu.objects.bulk_create(bulk)

        data = self.get_serializer(menu).data
        counts = {k: 0 for k in CATEGORY_ALIASES.keys()}
        for item in parsed_items:
            counts[item["categoria"]] += 1

        return Response(
            {
                "detail": "Carta procesada. Revisa los items antes de publicar.",
                "fecha": str(today),
                "counts": counts,
                "menu": data,
                "menu_id": menu.id,
                "status": "pending_review",
            },
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated, IsAdminUser],
        url_path="publish",
    )
    def publish(self, request, pk=None):
        """
        Publica un menú en estado borrador después de revisión manual.
        El admin puede haber editado los nombres de items.
        """
        menu = self.get_object()

        if menu.activo:
            return Response(
                {"detail": "Este menú ya está publicado."},
                status=400,
            )

        items_data = request.data.get("items", [])
        if not items_data:
            return Response(
                {"detail": "Debes enviar la lista de items revisados."},
                status=400,
            )

        try:
            with transaction.atomic():
                # Actualizar items con los nombres revisados/editados
                for item_data in items_data:
                    item_id = item_data.get("id")
                    nombre = item_data.get("nombre", "").strip()
                    if not nombre:
                        return Response(
                            {"detail": f"El item {item_id} requiere un nombre válido."},
                            status=400,
                        )
                    ItemMenu.objects.filter(id=item_id, menu=menu).update(nombre=nombre[:100])

                # Marcar menú como publicado
                menu.activo = True
                menu.save()

        except Exception as exc:
            return Response(
                {"detail": f"Error al publicar el menú: {exc}"},
                status=500,
            )

        data = self.get_serializer(menu).data
        return Response(
            {
                "detail": "Menú publicado correctamente.",
                "menu": data,
                "status": "published",
            },
            status=status.HTTP_200_OK,
        )
