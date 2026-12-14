from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0004_source_review_governance"),
    ]

    operations = [
        migrations.AddField(
            model_name="sourcedocument",
            name="source_file",
            field=models.FileField(blank=True, upload_to="medical_sources/%Y/%m/"),
        ),
        migrations.AddField(
            model_name="sourcedocument",
            name="file_sha256",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="sourcedocument",
            name="page_count",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
