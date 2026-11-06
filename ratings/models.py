"""Django-модели приложения ratings: отзывы пользователей об играх."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F

from catalog.models import Game
from members.models import User

MIN_SCORE = 0
MAX_SCORE = 10


class ReviewQuerySet(models.QuerySet):
    """Набор отзывов с готовыми выражениями для страниц проекта."""

    def with_names(self):
        """Добавить название игры и имя автора под именами из SQL ПР7.

        Шаблон review_item.html обращается к game_title и user_name,
        поэтому после перехода на ORM его не пришлось менять.
        """
        return self.annotate(
            game_title=F("game__title"),
            user_name=F("user__name"),
        )


class Review(models.Model):
    """Отзыв пользователя об игре с оценкой от 0 до 10."""

    # Отзыв не имеет смысла без игры: при удалении игры
    # её отзывы удаляются вместе с ней (CASCADE).
    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Игра",
    )

    # Пользователя с отзывами удалить нельзя (PROTECT):
    # история оценок каталога сохраняется.
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="reviews",
        verbose_name="Пользователь",
    )

    score = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(MIN_SCORE),
            MaxValueValidator(MAX_SCORE),
        ],
        verbose_name="Оценка",
    )

    comment = models.TextField(
        blank=True,
        default="",
        verbose_name="Комментарий",
    )

    objects = ReviewQuerySet.as_manager()

    class Meta:
        """Сортировка по умолчанию и названия модели для админ-панели."""

        ordering = ["id"]
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        constraints = [
            # Аналог CHECK (score BETWEEN 0 AND 10) из sql/schema.sql.
            models.CheckConstraint(
                condition=models.Q(score__gte=MIN_SCORE, score__lte=MAX_SCORE),
                name="review_score_between_0_and_10",
            ),
        ]

    def __str__(self):
        """Текстовое представление в админ-панели и Django shell."""
        return f"{self.game.title} – {self.user.name}: {self.score}/10"
