from django.db import migrations, models

import apps.accounts.models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_user_bio_user_language_user_theme_user_timezone_and_more")
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="avatar",
            field=models.FileField(
                blank=True,
                null=True,
                upload_to=apps.accounts.models.avatar_upload_to,
            ),
        ),
    ]
