import datetime

from django.db import migrations, models


def fill_semester_dates(apps, schema_editor):
    BeneficioSubsidio = apps.get_model("usuarios", "BeneficioSubsidio")
    today = datetime.date.today()
    for item in BeneficioSubsidio.objects.filter(
        semestre_inicio__isnull=True
    ):
        item.semestre_inicio = today
        item.semestre_fin = item.semestre_inicio
        item.save(update_fields=["semestre_inicio", "semestre_fin"])


def fill_semester_dates_fallback(apps, schema_editor):
    # No-op reverse migration.
    return


class Migration(migrations.Migration):

    dependencies = [
        ("usuarios", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="beneficiosubsidio",
            name="actualizado_en",
            field=models.DateTimeField(auto_now=True, null=True),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="beneficiosubsidio",
            name="semestre_fin",
            field=models.DateField(null=True),
        ),
        migrations.AddField(
            model_name="beneficiosubsidio",
            name="semestre_inicio",
            field=models.DateField(null=True),
        ),
        migrations.RunPython(fill_semester_dates, fill_semester_dates_fallback),
        migrations.AlterField(
            model_name="beneficiosubsidio",
            name="semestre_fin",
            field=models.DateField(),
        ),
        migrations.AlterField(
            model_name="beneficiosubsidio",
            name="semestre_inicio",
            field=models.DateField(),
        ),
        migrations.AddConstraint(
            model_name="beneficiosubsidio",
            constraint=models.UniqueConstraint(
                fields=("perfil", "dia_semana", "semestre_inicio"),
                name="uq_beneficio_perfil_dia_semestre",
            ),
        ),
    ]
