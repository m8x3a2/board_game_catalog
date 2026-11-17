"""Миграция данных: статус для отзывов, созданных до появления поля status.

До ПР10 все отзывы из базы показывались на сайте и входили в рейтинг,
поэтому существующие записи явно получают статус «Опубликован».
Пустые и неизвестные значения тоже заменяются на published.
"""

from django.db import migrations

PUBLISHED = "published"
KNOWN_STATUSES = ("published", "pending", "hidden")


def set_review_statuses(apps, schema_editor):
    """Проставить статус published всем отзывам без корректного статуса."""
    # Историческая модель: состояние Review на момент этой миграции.
    Review = apps.get_model("ratings", "Review")
    Review.objects.exclude(status__in=KNOWN_STATUSES).update(status=PUBLISHED)


def reset_review_statuses(apps, schema_editor):
    """Откат: до ПР10 все отзывы были видимыми, т. е. опубликованными."""
    Review = apps.get_model("ratings", "Review")
    Review.objects.update(status=PUBLISHED)


class Migration(migrations.Migration):

    dependencies = [
        ("ratings", "0002_review_status"),
    ]

    operations = [
        migrations.RunPython(set_review_statuses, reset_review_statuses),
    ]
