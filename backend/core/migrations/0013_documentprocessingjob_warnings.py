from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0012_unique_source_file_sha256"),
    ]

    operations = [
        migrations.AddField(
            model_name="documentprocessingjob",
            name="warnings",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
