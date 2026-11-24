"""Django-модели приложения catalog: категории и настольные игры.

Модели повторяют таблицы categories и games базы ПР7
(data/board_games.sqlite), но управляются миграциями Django.
"""

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Avg, Count, Q, Value
from django.db.models.functions import Coalesce, Round
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode

from models.game import rating_label

# Длина базовой части slug: к ней добавляется «-<id>», всё вместе ≤ 255.
SLUG_BASE_LENGTH = 240
MAX_IMAGE_SIZE = 5 * 1024 * 1024


def validate_image_size(image):
    """Ограничить размер изображения, загружаемого через форму."""
    if image.size > MAX_IMAGE_SIZE:
        raise ValidationError("Размер изображения не должен превышать 5 МБ.")


def make_base_slug(title):
    """Транслитерировать название в латиницу и привести к виду для URL.

    «Билет на поезд» → «bilet-na-poezd». Если в названии нет букв и цифр,
    используется запасное значение «game».
    """
    return slugify(unidecode(title))[:SLUG_BASE_LENGTH].strip("-") or "game"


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

        Учитываются только опубликованные отзывы: скрытые и непроверенные
        не влияют на рейтинг. Запрос строится от модели Game, поэтому игры
        без отзывов остаются в результате (аналог LEFT JOIN): для них
        Count() даёт 0, а Coalesce() заменяет пустое среднее на 0.
        """
        # Локальный импорт: модуль ratings.models сам импортирует Game.
        from ratings.models import Review

        published = Q(reviews__status=Review.Status.PUBLISHED)
        return self.annotate(
            reviews_count=Count("reviews", filter=published),
            average_rating=Coalesce(
                Round(Avg("reviews__score", filter=published), 1),
                Value(0.0),
            ),
        )


class Game(models.Model):
    """Настольная игра; каждая игра относится к одной категории."""

    title = models.CharField(
        max_length=250,
        verbose_name="Название",
    )

    # Латинский идентификатор для адреса /games/<slug>/, например
    # karkasson-1. Заполняется автоматически в save() и не редактируется.
    slug = models.SlugField(
        max_length=255,
        unique=True,
        editable=False,
        verbose_name="URL-идентификатор",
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
        help_text="Год первого издания игры, например 1995.",
    )

    image = models.ImageField(
        upload_to="games/",
        blank=True,
        validators=[validate_image_size],
        verbose_name="Изображение",
        help_text="Необязательное поле. Максимальный размер файла — 5 МБ.",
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

    def save(self, *args, **kwargs):
        """Сохранить игру и при необходимости сформировать slug.

        К транслитерированному названию добавляется id, поэтому игры
        с одинаковыми названиями получают разные адреса. Уже заданный slug
        не меняется, чтобы адрес страницы игры оставался постоянным.
        """
        if self.slug:
            super().save(*args, **kwargs)
            return
        base_slug = make_base_slug(self.title)
        if self.pk is None:
            # У новой записи ещё нет id: сначала сохраняем её,
            # затем дописываем slug с полученным идентификатором.
            super().save(*args, **kwargs)
            self.slug = f"{base_slug}-{self.pk}"
            super().save(update_fields=["slug"])
            return
        self.slug = f"{base_slug}-{self.pk}"
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        """Адрес карточки игры; используется в шаблонах и в Django Admin."""
        return reverse("catalog:detail", kwargs={"slug": self.slug})

    def rating_label(self, average):
        """Текстовая метка («Отлично», «Хорошо»…) для средней оценки."""
        return rating_label(average)
