"""Django-модели приложения ratings: отзывы пользователей об играх."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Case, F, Value, When

from catalog.models import Game
from members.models import User

MIN_SCORE = 0
MAX_SCORE = 10

# Отзыв с оценкой от 7 и выше считается положительным (поле is_positive).
POSITIVE_MIN_SCORE = 7


class ReviewQuerySet(models.QuerySet):
    """Набор отзывов с готовыми условиями и выражениями для страниц проекта.

    Методы возвращают QuerySet, поэтому их можно объединять в цепочки
    с обычными filter(), order_by() и друг с другом:
    Review.objects.published().for_game(game).
    """

    def published(self):
        """Опубликованные отзывы: только они видны на сайте и входят в рейтинг."""
        return self.filter(status=self.model.Status.PUBLISHED)

    def pending(self):
        """Отзывы, ожидающие проверки модератором."""
        return self.filter(status=self.model.Status.PENDING)

    def hidden(self):
        """Отзывы, скрытые модератором (запись сохраняется в базе)."""
        return self.filter(status=self.model.Status.HIDDEN)

    def for_game(self, game):
        """Отзывы указанной игры (объект Game или её идентификатор)."""
        return self.filter(game=game)

    def with_names(self):
        """Добавить название игры и имя автора под именами из SQL ПР7.

        Шаблон review_item.html обращается к game_title и user_name,
        поэтому после перехода на ORM его не пришлось менять.
        """
        return self.annotate(
            game_title=F("game__title"),
            user_name=F("user__name"),
        )


class ReviewManager(models.Manager.from_queryset(ReviewQuerySet)):
    """Менеджер Review.objects с методами ReviewQuerySet.

    objects.all() по-прежнему возвращает все отзывы, включая скрытые:
    фильтр по статусу применяется только при явном вызове published().
    """


class Review(models.Model):
    """Отзыв пользователя об игре с оценкой от 0 до 10."""

    class Status(models.TextChoices):
        """Состояние отзыва: в базе хранится код, на сайте – название."""

        PUBLISHED = "published", "Опубликован"
        PENDING = "pending", "На модерации"
        HIDDEN = "hidden", "Скрыт"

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
        help_text="Целое число от 0 до 10, где 10 – наивысшая оценка.",
    )

    comment = models.TextField(
        blank=True,
        default="",
        verbose_name="Комментарий",
    )

    # Скрытый или непроверенный отзыв не удаляется, а меняет статус:
    # на сайте и в рейтинге учитываются только опубликованные отзывы.
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PUBLISHED,
        verbose_name="Статус",
        help_text="Только опубликованные отзывы видны на сайте и входят в рейтинг.",
    )

    # Признак вычисляет сама база данных по значению score.
    is_positive = models.GeneratedField(
        expression=Case(
            When(score__gte=POSITIVE_MIN_SCORE, then=Value(True)),
            default=Value(False),
            output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(),
        # Значение хранится в столбце и пересчитывается при изменении score.
        db_persist=True,
        verbose_name="Положительный",
    )

    objects = ReviewManager()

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

    def publish(self):
        """Опубликовать отзыв: он появится на сайте и в рейтинге игры."""
        self.status = self.Status.PUBLISHED
        self.save(update_fields=["status"])

    def hide(self):
        """Скрыть отзыв, не удаляя запись из базы данных."""
        self.status = self.Status.HIDDEN
        self.save(update_fields=["status"])
