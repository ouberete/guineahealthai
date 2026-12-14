from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0002_sourcechunk"),
    ]

    operations = [
        migrations.RenameIndex(
            model_name="sourcedocument",
            old_name="core_source_status_topic_idx",
            new_name="core_source_status_57ae52_idx",
        ),
    ]
