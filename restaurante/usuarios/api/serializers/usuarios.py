from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import serializers
from restaurante.usuarios.models import PerfilUsuario, BeneficioSubsidio


class PerfilUsuarioSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(source="user.get_full_name", read_only=True)

    class Meta:
        model = PerfilUsuario
        fields = [
            "id",
            "nombre",
            "telefono",
            "es_estudiante",
            "codigo_estudiante",
            "correo_institucional",
            "deuda_pendiente",
            "bloqueado_por_deuda",
        ]


class BeneficioSubsidioSerializer(serializers.ModelSerializer):
    class Meta:
        model = BeneficioSubsidio
        fields = "__all__"


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True)
    username = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        email = attrs.get("email", "").strip().lower()
        username = attrs.get("username", "").strip().lower()

        if not email and not username:
            raise serializers.ValidationError(
                "Debes enviar al menos correo o username."
            )

        if not username:
            username = email
        if not email:
            email = f"{username}@correo.univalle.edu.co"

        if User.objects.filter(username=username).exists():
            raise serializers.ValidationError("El username ya existe.")
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("El correo ya existe.")

        attrs["username"] = username
        attrs["email"] = email
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            first_name=validated_data["first_name"].strip(),
            last_name=validated_data.get("last_name", "").strip(),
            password=validated_data["password"],
        )

        PerfilUsuario.objects.get_or_create(
            user=user,
            defaults={"correo_institucional": validated_data["email"]},
        )
        return user


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        identifier = attrs["identifier"].strip().lower()
        password = attrs["password"]

        user = authenticate(username=identifier, password=password)
        if user is None:
            try:
                matched_user = User.objects.get(email__iexact=identifier)
            except User.DoesNotExist:
                matched_user = None

            if matched_user is not None:
                user = authenticate(username=matched_user.username, password=password)

        if user is None:
            raise serializers.ValidationError("Credenciales invalidas.")

        attrs["user"] = user
        return attrs


class UserMeSerializer(serializers.ModelSerializer):
    is_admin = serializers.BooleanField(source="is_staff", read_only=True)
    perfil = PerfilUsuarioSerializer(read_only=True, source="perfilusuario")

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_admin",
            "perfil",
        ]
