import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
import pgvector.django


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0008_documentprocessingjob"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="VectorizationJob",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("queued", "En attente"), ("running", "En cours"), ("succeeded", "Terminé"), ("failed", "Échec")], db_index=True, default="queued", max_length=20)),
                ("model_name", models.CharField(max_length=120)),
                ("embedding_dimensions", models.PositiveSmallIntegerField(default=1024)),
                ("batch_size", models.PositiveSmallIntegerField(default=8)),
                ("total_chunks", models.PositiveIntegerField(default=0)),
                ("processed_chunks", models.PositiveIntegerField(default=0)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="source_vectorization_jobs", to=settings.AUTH_USER_MODEL)),
                ("source", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="vectorization_jobs", to="core.sourcedocument")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="vectorizationjob",
            index=models.Index(fields=["status", "created_at"], name="vecjob_status_created_idx"),
        ),
        migrations.AddConstraint(
            model_name="vectorizationjob",
            constraint=models.UniqueConstraint(condition=models.Q(("status__in", ["queued", "running"])), fields=("source",), name="one_active_vectorization_per_source"),
        ),
        migrations.CreateModel(
            name="VectorizationChunk",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("embedding", pgvector.django.vector.VectorField(dimensions=1024)),
                ("content_sha256", models.CharField(max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("job", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="staged_vectors", to="core.vectorizationjob")),
                ("source_chunk", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.sourcechunk")),
            ],
        ),
        migrations.AddConstraint(
            model_name="vectorizationchunk",
            constraint=models.UniqueConstraint(fields=("job", "source_chunk"), name="unique_staged_vector_per_chunk"),
        ),
    ]
