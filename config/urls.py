from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)
from rest_framework.authtoken.views import obtain_auth_token

from restaurante.usuarios.api.views.usuarios import (
    ImportSubsidiesAPIView,
    LoginAPIView,
    MeAPIView,
    RegisterAPIView,
)

urlpatterns = [
    # Admin
    path(settings.ADMIN_URL, admin.site.urls),

    # API
    path("api/", include("config.api_router")),

    # Auth
    path("api/auth-token/", obtain_auth_token),
    path("api/auth/login/", LoginAPIView.as_view()),
    path("api/auth/register/", RegisterAPIView.as_view()),
    path("api/auth/me/", MeAPIView.as_view()),

    # Usuarios
    path("api/usuarios/subsidios/importar/", ImportSubsidiesAPIView.as_view()),

    # Docs
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
