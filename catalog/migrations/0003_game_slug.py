"""Добавление поля slug (пока без уникальности) и подсказки к году выпуска."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0002_alter_game_title"),
    ]

    operations = [
        migrations.AddField(
            model_name="game",
            name="slug",
            field=models.SlugField(
                blank=True,
                default="",
                editable=False,
                max_length=255,
                verbose_name="URL-идентификатор",
            ),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name="game",
            name="release_year",
            field=models.PositiveSmallIntegerField(
                help_text="Год первого издания игры, например 1995.",
                verbose_name="Год выпуска",
            ),
        ),
    ]
