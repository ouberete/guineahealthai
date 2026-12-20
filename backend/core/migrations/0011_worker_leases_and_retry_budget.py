import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0010_sourcechunk_embedding_model"),
    ]

    operations = [
        migrations.AddField(
            model_name="documentprocessingjob",
            name="lease_id",
            field=models.UUIDField(blank=True, db_index=True, editable=False, null=True),
        ),
        migrations.AddField(
            model_name="vectorizationjob",
            name="attempts",
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="vectorizationjob",
            name="max_attempts",
            field=models.PositiveSmallIntegerField(default=3),
        ),
        migrations.AddField(
            model_name="vectorizationjob",
            name="lease_id",
            field=models.UUIDField(blank=True, db_index=True, editable=False, null=True),
        ),
    ]
