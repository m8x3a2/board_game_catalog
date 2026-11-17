"""Добавление статуса отзыва (TextChoices) и подсказки к оценке."""

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ratings", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="review",
            name="status",
            field=models.CharField(
                choices=[
                    ("published", "Опубликован"),
                    ("pending", "На модерации"),
                    ("hidden", "Скрыт"),
                ],
                default="published",
                help_text=(
                    "Только опубликованные отзывы видны на сайте и входят в рейтинг."
                ),
                max_length=10,
                verbose_name="Статус",
            ),
        ),
        migrations.AlterField(
            model_name="review",
            name="score",
            field=models.PositiveSmallIntegerField(
                help_text="Целое число от 0 до 10, где 10 – наивысшая оценка.",
                validators=[
                    django.core.validators.MinValueValidator(0),
                    django.core.validators.MaxValueValidator(10),
                ],
                verbose_name="Оценка",
            ),
        ),
    ]
