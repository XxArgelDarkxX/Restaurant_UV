FROM python:3.12-slim

# Evita archivos basura y logs mal manejados
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Carpeta de trabajo dentro del contenedor
WORKDIR /app

# Copiamos dependencias primero (mejor cache)
COPY requirements.txt .

RUN apt-get update \
	&& apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-spa \
	&& rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip && pip install -r requirements.txt

# Copiamos el resto del proyecto
COPY . .

EXPOSE 8080

# Comando para iniciar Django
CMD ["python", "manage.py", "runserver", "0.0.0.0:8080"]
