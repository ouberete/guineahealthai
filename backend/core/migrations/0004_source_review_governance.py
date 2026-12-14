import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("core", "0003_rename_source_status_topic_index"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="sourcedocument",
            options={
                "ordering": ["-updated_at"],
                "permissions": [
                    ("can_approve_medical_sources", "Peut approuver ou rejeter les sources médicales"),
                ],
            },
        ),
        migrations.CreateModel(
            name="SourceReviewEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(
                    choices=[
                        ("submitted", "Soumis en revue"),
                        ("approved", "Approuvé"),
                        ("rejected", "Rejeté"),
                        ("archived", "Archivé"),
                    ],
                    max_length=20,
                )),
                ("from_status", models.CharField(
                    choices=[
                        ("draft", "Brouillon"),
                        ("in_review", "En revue"),
                        ("approved", "Approuvé"),
                        ("rejected", "Rejeté"),
                        ("archived", "Archivé"),
                    ],
                    max_length=20,
                )),
                ("to_status", models.CharField(
                    choices=[
                        ("draft", "Brouillon"),
                        ("in_review", "En revue"),
                        ("approved", "Approuvé"),
                        ("rejected", "Rejeté"),
                        ("archived", "Archivé"),
                    ],
                    max_length=20,
                )),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="health_source_review_events",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("source", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="review_events",
                    to="core.sourcedocument",
                )),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
