from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("sleep", "0003_userprofile"),
    ]

    operations = [
        migrations.AddField(
            model_name="sleeprecord",
            name="source",
            field=models.CharField(default="manual", max_length=10),
        ),
        migrations.AddField(
            model_name="sleeprecord",
            name="start_time",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="sleeprecord",
            name="end_time",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
