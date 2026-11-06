"""Django-модели приложения catalog: категории и настольные игры.

Модели повторяют таблицы categories и games базы ПР7
(data/board_games.sqlite), но управляются миграциями Django.
"""

from django.db import models
from django.db.models import Avg, Count, Value
from django.db.models.functions import Coalesce, Round

from models.game import rating_label


class Category(models.Model):
    """Категория (жанр) настольной игры."""

    # Название категории; в ПР7 было ограничение UNIQUE.
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Название категории",
    )

    # Описание может отсутствовать (DEFAULT '' в таблице ПР7).
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Описание",
    )

    class Meta:
        """Сортировка по умолчанию и названия модели для админ-панели."""

        ordering = ["name"]
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        """Текстовое представление в админ-панели и Django shell."""
        return self.name


class GameQuerySet(models.QuerySet):
    """Набор игр с выражениями, общими для каталога и статистики."""

    def with_rating(self):
        """Добавить число отзывов и среднюю оценку (с округлением до 0,1).

        Запрос строится от модели Game, поэтому игры без отзывов остаются
        в результате (аналог LEFT JOIN): для них Count() даёт 0, а Coalesce()
        заменяет пустое среднее на 0.
        """
        return self.annotate(
            reviews_count=Count("reviews"),
            average_rating=Coalesce(
                Round(Avg("reviews__score"), 1),
                Value(0.0),
            ),
        )


class Game(models.Model):
    """Настольная игра; каждая игра относится к одной категории."""

    title = models.CharField(
        max_length=200,
        verbose_name="Название",
    )

    # Связь «многие к одному»: в категории много игр.
    # PROTECT не даёт удалить категорию, пока в ней есть игры.
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="games",
        verbose_name="Категория",
    )

    release_year = models.PositiveSmallIntegerField(
        verbose_name="Год выпуска",
    )

    objects = GameQuerySet.as_manager()

    class Meta:
        """Сортировка по умолчанию и названия модели для админ-панели."""

        ordering = ["title"]
        verbose_name = "Игра"
        verbose_name_plural = "Игры"

    def __str__(self):
        """Текстовое представление в админ-панели и Django shell."""
        return f"{self.title} ({self.release_year})"

    def rating_label(self, average):
        """Текстовая метка («Отлично», «Хорошо»…) для средней оценки."""
        return rating_label(average)
