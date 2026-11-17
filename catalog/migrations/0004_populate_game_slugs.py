"""Миграция данных: заполнение slug у игр, созданных до его появления."""

from django.db import migrations
from django.utils.text import slugify
from unidecode import unidecode


def populate_game_slugs(apps, schema_editor):
    """Сформировать slug вида «karkasson-1» для каждой существующей игры."""
    # Историческая модель: состояние Game на момент этой миграции.
    Game = apps.get_model("catalog", "Game")
    for game in Game.objects.order_by("pk"):
        base_slug = slugify(unidecode(game.title))[:240].strip("-") or "game"
        # id в конце гарантирует уникальность при одинаковых названиях.
        game.slug = f"{base_slug}-{game.pk}"
        game.save(update_fields=["slug"])


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0003_game_slug"),
    ]

    operations = [
        migrations.RunPython(populate_game_slugs, migrations.RunPython.noop),
    ]
