from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("buildings", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="accesspolicy",
            name="max_visitor_stay_days",
            field=models.PositiveIntegerField(default=7),
        ),
    ]
