"""
Comando de Django para generar códigos QR para las mesas del restaurante.
Los códigos QR contienen la URL del menú con el parámetro de mesa.

Uso:
    python manage.py generar_qr_mesas --inicio 1 --fin 20
    python manage.py generar_qr_mesas --mesa 5
"""

import os
import qrcode
from django.core.management.base import BaseCommand
from restaurante.mesas.models import Mesa


class Command(BaseCommand):
    help = "Genera códigos QR para las mesas del restaurante"

    def add_arguments(self, parser):
        parser.add_argument(
            "--mesa",
            type=int,
            help="Número de mesa individual para generar QR",
        )
        parser.add_argument(
            "--inicio",
            type=int,
            default=1,
            help="Número de mesa inicial (por defecto: 1)",
        )
        parser.add_argument(
            "--fin",
            type=int,
            default=20,
            help="Número de mesa final (por defecto: 20)",
        )
        parser.add_argument(
            "--url-base",
            type=str,
            default="http://localhost:8080/menu",
            help="URL base del menú (por defecto: http://localhost:8080/menu)",
        )
        parser.add_argument(
            "--output",
            type=str,
            default="qr_mesas",
            help="Directorio de salida para los QR (por defecto: qr_mesas)",
        )

    def handle(self, *args, **options):
        mesa_individual = options.get("mesa")
        inicio = options.get("inicio")
        fin = options.get("fin")
        url_base = options.get("url_base")
        output_dir = options.get("output")

        # Crear directorio de salida si no existe
        os.makedirs(output_dir, exist_ok=True)

        if mesa_individual:
            # Generar QR para una mesa específica
            self.generar_qr_mesa(mesa_individual, url_base, output_dir)
        else:
            # Generar QR para un rango de mesas
            for numero_mesa in range(inicio, fin + 1):
                self.generar_qr_mesa(numero_mesa, url_base, output_dir)

        self.stdout.write(
            self.style.SUCCESS(
                f"\n✓ Códigos QR generados exitosamente en '{output_dir}/'"
            )
        )

    def generar_qr_mesa(self, numero_mesa, url_base, output_dir):
        """Genera un código QR para una mesa específica"""

        # Crear o actualizar mesa en la base de datos
        mesa, created = Mesa.objects.get_or_create(numero=numero_mesa)

        # URL con parámetro de mesa
        url_menu = f"{url_base}?mesa={numero_mesa}"

        # Guardar código QR en el modelo
        mesa.codigo_qr = url_menu
        mesa.save()

        # Generar imagen QR
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(url_menu)
        qr.make(fit=True)

        # Crear imagen
        img = qr.make_image(fill_color="black", back_color="white")

        # Guardar imagen
        filename = f"mesa_{numero_mesa:02d}.png"
        filepath = os.path.join(output_dir, filename)
        img.save(filepath)

        action = "creada" if created else "actualizada"
        self.stdout.write(
            self.style.SUCCESS(
                f"Mesa {numero_mesa} {action} - QR guardado en {filepath}"
            )
        )
