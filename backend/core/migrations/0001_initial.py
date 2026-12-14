import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="SourceDocument",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=300)),
                ("organization", models.CharField(blank=True, max_length=200)),
                ("url", models.URLField(blank=True, max_length=1000)),
                ("document_type", models.CharField(choices=[("guideline", "Recommandation"), ("publication", "Publication"), ("patient_info", "Information patient"), ("other", "Autre")], default="other", max_length=30)),
                ("language", models.CharField(default="fr", max_length=20)),
                ("topic", models.CharField(blank=True, max_length=120)),
                ("summary", models.TextField(blank=True)),
                ("content_text", models.TextField(blank=True, help_text="Contenu extrait, réservé à l'équipe autorisée.")),
                ("version", models.CharField(blank=True, max_length=80)),
                ("published_at", models.DateField(blank=True, null=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("status", models.CharField(choices=[("draft", "Brouillon"), ("in_review", "En revue"), ("approved", "Approuvé"), ("rejected", "Rejeté"), ("archived", "Archivé")], db_index=True, default="draft", max_length=20)),
                ("review_notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_health_sources", to=settings.AUTH_USER_MODEL)),
                ("reviewer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reviewed_health_sources", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.AddIndex(model_name="sourcedocument", index=models.Index(fields=["status", "topic"], name="core_source_status_topic_idx")),
    ]
