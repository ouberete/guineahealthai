import django.db.models.deletion
from django.db import migrations, models
import pgvector.django

class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [
        pgvector.django.VectorExtension(),
        migrations.CreateModel(
            name="SourceChunk",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("chunk_index", models.PositiveIntegerField()),
                ("content", models.TextField()),
                ("embedding", pgvector.django.VectorField(blank=True, dimensions=1024, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("source", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="chunks", to="core.sourcedocument")),
            ],
            options={"ordering": ["source_id", "chunk_index"]},
        ),
        migrations.AddConstraint(
            model_name="sourcechunk",
            constraint=models.UniqueConstraint(fields=("source", "chunk_index"), name="unique_source_chunk_index"),
        ),
    ]
