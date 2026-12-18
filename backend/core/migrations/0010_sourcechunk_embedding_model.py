from django.db import migrations, models


def tag_existing_embeddings(apps, schema_editor):
    SourceChunk = apps.get_model("core", "SourceChunk")
    # The existing project index was generated with the configured BGE-M3 model.
    SourceChunk.objects.filter(embedding__isnull=False).update(
        embedding_model="bge-m3:latest"
    )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0009_vectorization_jobs"),
    ]

    operations = [
        migrations.AddField(
            model_name="sourcechunk",
            name="embedding_model",
            field=models.CharField(blank=True, default="", max_length=120),
        ),
        migrations.RunPython(tag_existing_embeddings, migrations.RunPython.noop),
    ]
