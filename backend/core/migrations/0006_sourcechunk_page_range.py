from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0005_source_pdf_metadata")]

    operations = [
        migrations.AddField(
            model_name="sourcechunk",
            name="page_start",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="sourcechunk",
            name="page_end",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
