import csv
import io
import re
import secrets
import string
import unicodedata
from calendar import monthrange
from datetime import date

from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from restaurante.usuarios.api.serializers.usuarios import (
	LoginSerializer,
	RegisterSerializer,
	UserMeSerializer,
)
from restaurante.usuarios.models import BeneficioSubsidio, PerfilUsuario


ALLOWED_DAY_KEYS = {
	"lunes": 0,
	"martes": 1,
	"miercoles": 2,
	"jueves": 3,
	"viernes": 4,
	"sabado": 5,
}

DAY_LABELS = {
	0: "lunes",
	1: "martes",
	2: "miercoles",
	3: "jueves",
	4: "viernes",
	5: "sabado",
}


def _normalize_text(value):
	raw = (value or "").strip().lower()
	normalized = unicodedata.normalize("NFD", raw)
	normalized = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
	normalized = re.sub(r"\s+", " ", normalized)
	return normalized


def _safe_token(value):
	normalized = _normalize_text(value)
	normalized = re.sub(r"[^a-z0-9 ]", "", normalized)
	return normalized.strip()


def _extract_name_parts(full_name):
	clean = _safe_token(full_name)
	if not clean:
		return None, None

	if "," in full_name:
		last_names_raw, first_names_raw = full_name.split(",", 1)
		first_names = _safe_token(first_names_raw).split()
		last_names = _safe_token(last_names_raw).split()
		first_name = first_names[0] if first_names else None
		first_last_name = last_names[0] if last_names else None
		return first_name, first_last_name

	tokens = clean.split()
	if len(tokens) == 1:
		return tokens[0], tokens[0]
	if len(tokens) == 2:
		return tokens[0], tokens[1]

	# Heuristica para nombres completos en formato "nombres apellidos".
	return tokens[0], tokens[-2]


def _build_institutional_email(full_name):
	first_name, first_last_name = _extract_name_parts(full_name)
	if not first_name or not first_last_name:
		return None
	return f"{first_last_name}.{first_name}@correounivalle.edu.co"


def _build_random_password(length=15):
	alphabet = string.ascii_letters + string.digits
	return "".join(secrets.choice(alphabet) for _ in range(length))


def _current_semester_window(today):
	if today.month <= 6:
		end_month = 6
	else:
		end_month = 12

	end_day = min(today.day, monthrange(today.year, end_month)[1])
	semester_start = date(today.year, today.month, today.day)
	semester_end = date(today.year, end_month, end_day)
	return semester_start, semester_end


def _is_active_mark(value):
	if value is None:
		return False
	normalized = _normalize_text(str(value))
	return normalized in {"x", "1", "si", "s", "true", "ok"}


def _build_credentials_csv(rows):
	stream = io.StringIO()
	writer = csv.DictWriter(
		stream,
		fieldnames=[
			"linea",
			"nombre",
			"email",
			"username",
			"password",
			"estado",
			"dias_habilitados",
		],
	)
	writer.writeheader()
	for row in rows:
		writer.writerow(row)
	return stream.getvalue()


def _send_welcome_credentials_email(email, username, password):
	subject = "Acceso Sistema Restaurante UV"
	message = (
		"Hola,\n\n"
		"Tu cuenta de acceso para el sistema de subsidios ha sido creada.\n\n"
		f"Usuario: {username}\n"
		f"Correo institucional: {email}\n"
		f"Contrasena temporal: {password}\n\n"
		"Recomendacion: inicia sesion y cambia esta contrasena lo antes posible.\n\n"
		"Restaurante UV"
	)

	# Usa EMAIL_HOST_USER si existe; de lo contrario Django aplicara el backend configurado.
	from_email = None
	send_mail(
		subject=subject,
		message=message,
		from_email=from_email,
		recipient_list=[email],
		fail_silently=False,
	)


def _read_csv_rows(uploaded_file):
	content = uploaded_file.read().decode("utf-8-sig")
	stream = io.StringIO(content)
	reader = csv.DictReader(stream)
	return [row for row in reader]


def _read_xlsx_rows(uploaded_file):
	try:
		from openpyxl import load_workbook
	except ImportError as exc:
		raise ValueError(
			"Para importar archivos .xlsx debes instalar openpyxl."
		) from exc

	workbook = load_workbook(uploaded_file, read_only=True, data_only=True)
	sheet = workbook.active
	rows = list(sheet.iter_rows(values_only=True))
	if not rows:
		return []

	headers = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
	payload = []
	for row in rows[1:]:
		row_values = list(row)
		item = {}
		for idx, header in enumerate(headers):
			item[header] = row_values[idx] if idx < len(row_values) else None
		payload.append(item)
	return payload


def _resolve_name_column(headers):
	for header in headers:
		normalized = _normalize_text(header)
		if "nombre" in normalized:
			return header
	return None


def _resolve_day_columns(headers):
	mapping = {}
	for header in headers:
		normalized = _normalize_text(header)
		for day_key, day_index in ALLOWED_DAY_KEYS.items():
			if day_key in normalized:
				mapping[header] = day_index
				break
	return mapping


def _prune_old_semesters(perfil):
	semester_starts = list(
		BeneficioSubsidio.objects.filter(perfil=perfil)
		.order_by("-semestre_inicio")
		.values_list("semestre_inicio", flat=True)
		.distinct()
	)

	if len(semester_starts) <= 10:
		return

	starts_to_delete = semester_starts[10:]
	BeneficioSubsidio.objects.filter(
		perfil=perfil,
		semestre_inicio__in=starts_to_delete,
	).delete()


def _sync_subsidy_days(perfil, semester_start, semester_end, allowed_days):
	BeneficioSubsidio.objects.filter(
		perfil=perfil,
		semestre_inicio=semester_start,
	).delete()

	for day_index in sorted(allowed_days):
		BeneficioSubsidio.objects.create(
			perfil=perfil,
			dia_semana=day_index,
			activo=True,
			semestre_inicio=semester_start,
			semestre_fin=semester_end,
		)

	_prune_old_semesters(perfil)


class RegisterAPIView(APIView):
	permission_classes = [AllowAny]

	def post(self, request):
		serializer = RegisterSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		user = serializer.save()
		token, _ = Token.objects.get_or_create(user=user)

		return Response(
			{
				"token": token.key,
				"user": UserMeSerializer(user).data,
			},
			status=status.HTTP_201_CREATED,
		)


class LoginAPIView(APIView):
	permission_classes = [AllowAny]

	def post(self, request):
		serializer = LoginSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		user = serializer.validated_data["user"]
		token, _ = Token.objects.get_or_create(user=user)

		return Response(
			{
				"token": token.key,
				"user": UserMeSerializer(user).data,
			},
			status=status.HTTP_200_OK,
		)


class MeAPIView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request):
		return Response(UserMeSerializer(request.user).data, status=status.HTTP_200_OK)


class ImportSubsidiesAPIView(APIView):
	permission_classes = [IsAdminUser]
	parser_classes = [MultiPartParser, FormParser]

	@transaction.atomic
	def post(self, request):
		download_credentials = _is_active_mark(request.data.get("download_credentials"))
		send_credentials_email = _is_active_mark(request.data.get("send_credentials_email"))

		uploaded_file = request.FILES.get("file")
		if uploaded_file is None:
			return Response(
				{"detail": "Debes enviar un archivo en el campo 'file'."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		filename = uploaded_file.name.lower()
		if filename.endswith(".csv"):
			rows = _read_csv_rows(uploaded_file)
		elif filename.endswith(".xlsx"):
			try:
				rows = _read_xlsx_rows(uploaded_file)
			except ValueError as err:
				return Response(
					{"detail": str(err)},
					status=status.HTTP_400_BAD_REQUEST,
				)
		else:
			return Response(
				{"detail": "Formato no soportado. Usa .csv o .xlsx."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		if not rows:
			return Response(
				{"detail": "El archivo no contiene filas para procesar."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		headers = list(rows[0].keys())
		name_column = _resolve_name_column(headers)
		if not name_column:
			return Response(
				{"detail": "No se encontro una columna de nombre del estudiante."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		day_columns = _resolve_day_columns(headers)
		if not day_columns:
			return Response(
				{"detail": "No se encontraron columnas de dias (lunes a sabado)."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		today = timezone.localdate()
		semester_start, semester_end = _current_semester_window(today)

		created_count = 0
		updated_count = 0
		skipped_count = 0
		created_credentials = []
		credentials_rows = []
		emails_sent = 0
		email_errors = []
		errors = []

		for index, row in enumerate(rows, start=2):
			full_name = str(row.get(name_column, "")).strip()
			if not full_name:
				skipped_count += 1
				continue

			institutional_email = _build_institutional_email(full_name)
			if not institutional_email:
				errors.append(
					{
						"line": index,
						"name": full_name,
						"reason": "No se pudo generar correo institucional.",
					}
				)
				continue

			first_name, first_last_name = _extract_name_parts(full_name)
			allowed_days = {
				day_index
				for column, day_index in day_columns.items()
				if _is_active_mark(row.get(column))
			}
			allowed_days_label = ", ".join(DAY_LABELS[d] for d in sorted(allowed_days))

			user = User.objects.filter(email__iexact=institutional_email).first()
			generated_password = None
			created_now = False

			if user is None:
				generated_password = _build_random_password(15)
				username_base = institutional_email.split("@")[0]
				username = username_base
				suffix = 1
				while User.objects.filter(username=username).exists():
					suffix += 1
					username = f"{username_base}{suffix}"

				user = User.objects.create_user(
					username=username,
					email=institutional_email,
					first_name=first_name or "",
					last_name=first_last_name or "",
					password=generated_password,
				)
				created_now = True

			perfil, _ = PerfilUsuario.objects.get_or_create(
				user=user,
				defaults={
					"es_estudiante": True,
					"correo_institucional": institutional_email,
				},
			)

			perfil.es_estudiante = True
			perfil.correo_institucional = institutional_email
			perfil.save(update_fields=["es_estudiante", "correo_institucional"])

			_sync_subsidy_days(
				perfil=perfil,
				semester_start=semester_start,
				semester_end=semester_end,
				allowed_days=allowed_days,
			)

			if created_now:
				created_count += 1
				created_credentials.append(
					{
						"name": full_name,
						"email": institutional_email,
						"username": user.username,
						"password": generated_password,
					}
				)

				if send_credentials_email:
					try:
						_send_welcome_credentials_email(
							email=institutional_email,
							username=user.username,
							password=generated_password,
						)
						emails_sent += 1
					except Exception as exc:
						email_errors.append(
							{
								"line": index,
								"name": full_name,
								"email": institutional_email,
								"reason": str(exc),
							}
						)
			else:
				updated_count += 1

			credentials_rows.append(
				{
					"linea": index,
					"nombre": full_name,
					"email": institutional_email,
					"username": user.username,
					"password": generated_password or "",
					"estado": "creado" if created_now else "existente",
					"dias_habilitados": allowed_days_label,
				}
			)

		credentials_csv = ""
		credentials_file_name = ""
		if download_credentials and credentials_rows:
			credentials_csv = _build_credentials_csv(credentials_rows)
			credentials_file_name = f"subsidios_credenciales_{today.isoformat()}.csv"

		return Response(
			{
				"semester_start": semester_start,
				"semester_end": semester_end,
				"created_count": created_count,
				"updated_count": updated_count,
				"skipped_count": skipped_count,
				"errors": errors,
				"created_credentials": created_credentials,
				"emails_sent": emails_sent,
				"email_errors": email_errors,
				"credentials_file_name": credentials_file_name,
				"credentials_csv": credentials_csv,
			},
			status=status.HTTP_200_OK,
		)
