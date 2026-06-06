from django.contrib.auth.models import User
from django.db import models

class PerfilUsuario(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    telefono = models.CharField(max_length=20, blank=True)
    es_estudiante = models.BooleanField(default=False)
    codigo_estudiante = models.CharField(max_length=20, blank=True)
    correo_institucional = models.EmailField(blank=True)
    deuda_pendiente = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bloqueado_por_deuda = models.BooleanField(default=False)

    def __str__(self):
        return self.user.get_full_name()


class BeneficioSubsidio(models.Model):
    perfil = models.ForeignKey(PerfilUsuario, on_delete=models.CASCADE)
    dia_semana = models.IntegerField(
        choices=[
            (0, "Lunes"),
            (1, "Martes"),
            (2, "Miércoles"),
            (3, "Jueves"),
            (4, "Viernes"),
            (5, "Sábado"),
        ]
    )
    activo = models.BooleanField(default=True)
    semestre_inicio = models.DateField()
    semestre_fin = models.DateField()
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["perfil", "dia_semana", "semestre_inicio"],
                name="uq_beneficio_perfil_dia_semestre",
            )
        ]

    def __str__(self):
        return (
            f"{self.perfil.user.username} - dia {self.dia_semana} "
            f"({self.semestre_inicio} a {self.semestre_fin})"
        )
