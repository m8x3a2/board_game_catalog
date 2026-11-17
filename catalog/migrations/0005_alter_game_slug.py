"""Ограничение уникальности slug после заполнения существующих записей."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0004_populate_game_slugs"),
    ]

    operations = [
        migrations.AlterField(
            model_name="game",
            name="slug",
            field=models.SlugField(
                editable=False,
                max_length=255,
                unique=True,
                verbose_name="URL-идентификатор",
            ),
        ),
    ]
