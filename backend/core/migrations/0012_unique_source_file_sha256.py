from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0011_worker_leases_and_retry_budget"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="sourcedocument",
            constraint=models.UniqueConstraint(
                fields=("file_sha256",),
                condition=~models.Q(file_sha256=""),
                name="unique_source_file_sha256",
            ),
        ),
    ]
