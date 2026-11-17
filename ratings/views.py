"""View-функции раздела отзывов: список, отдельный отзыв и статистика.

Данные читаются из базы Django (db.sqlite3) через модели ORM; прямые
SQL-запросы ПР7 (sql/queries.sql) представления больше не используют.
"""

from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Max, Min, Q, Value
from django.db.models.functions import Coalesce, Lower, Round
from django.shortcuts import get_object_or_404, render

from catalog.models import Category, Game
from members.models import User

from .models import MAX_SCORE, MIN_SCORE, Review

REVIEWS_PER_PAGE = 5

# Разрешённые значения параметра sort и соответствующие поля order_by().
REVIEW_SORT_FIELDS = {
    "id": ("id",),
    "score": ("-score", "id"),
    "game": ("game__title", "id"),
    "user": ("user__name", "id"),
}
REVIEW_SORT_LABELS = {
    "id": "порядку добавления",
    "score": "оценке (сначала высокие)",
    "game": "игре",
    "user": "пользователю",
}
DEFAULT_REVIEW_SORT = "id"

POPULAR_MIN_REVIEWS = 2
POPULAR_MIN_RATING = 8
TOP_GAMES_LIMIT = 3


def _id_param(value):
    """Вернуть идентификатор из GET-параметра или None, если он некорректен."""
    return int(value) if value.isdigit() else None


def reviews(request):
    """Страница /reviews/: отзывы с фильтрами, поиском, сортировкой и страницами."""
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    user = request.GET.get("user", "").strip()
    min_score = request.GET.get("min_score", "").strip()
    with_comment = request.GET.get("with_comment") == "1"
    sort = request.GET.get("sort", DEFAULT_REVIEW_SORT)
    if sort not in REVIEW_SORT_FIELDS:
        sort = DEFAULT_REVIEW_SORT
    error = None

    # На сайте показываются только опубликованные отзывы (метод менеджера).
    reviews_data = Review.objects.published()

    # Фильтр по полю связанной модели: категория игры отзыва.
    category_id = _id_param(category)
    if category_id:
        reviews_data = reviews_data.filter(game__category_id=category_id)

    # Фильтр по внешнему ключу: автор отзыва.
    user_id = _id_param(user)
    if user_id:
        reviews_data = reviews_data.filter(user_id=user_id)

    if min_score:
        score = _id_param(min_score)
        if score is None or not MIN_SCORE <= score <= MAX_SCORE:
            error = f"Оценка должна быть числом от {MIN_SCORE} до {MAX_SCORE}."
        else:
            reviews_data = reviews_data.filter(score__gte=score)

    if with_comment:
        # Исключаем отзывы без текста комментария.
        reviews_data = reviews_data.exclude(comment="")

    if query:
        # Поиск по нескольким полям: комментарий, название игры, имя автора.
        text = query.lower()
        reviews_data = reviews_data.annotate(
            comment_lower=Lower("comment"),
            game_lower=Lower("game__title"),
            user_lower=Lower("user__name"),
        ).filter(
            Q(comment_lower__contains=text)
            | Q(game_lower__contains=text)
            | Q(user_lower__contains=text),
        )

    # Только нужные шаблону поля; названия берутся из связанных моделей.
    reviews_data = (
        reviews_data.with_names()
        .order_by(*REVIEW_SORT_FIELDS[sort])
        .values("id", "score", "comment", "game_title", "user_name")
    )

    # Пагинация применяется после фильтрации и сортировки.
    paginator = Paginator(reviews_data, REVIEWS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "reviews": page_obj,
        "page_obj": page_obj,
        "query": query,
        "selected_category": category,
        "selected_user": user,
        "min_score": min_score,
        "with_comment": with_comment,
        "sort": sort,
        "sort_labels": REVIEW_SORT_LABELS,
        "categories": Category.objects.order_by("name"),
        "users": User.objects.order_by("name"),
        "score_choices": range(MIN_SCORE, MAX_SCORE + 1),
        "error": error,
    }
    return render(request, "ratings/review_list.html", context)


def review_detail(request, review_id):
    """Страница /reviews/<id>/: отзыв со связанными игрой и пользователем."""
    # Игра, её категория и автор загружаются одним запросом с JOIN.
    # Скрытый или непроверенный отзыв на сайте недоступен (код 404).
    review = get_object_or_404(
        Review.objects.published().select_related("game__category", "user"),
        pk=review_id,
    )
    return render(request, "ratings/review_detail.html", {"review": review})


def statistics(request):
    """Страница /reviews/statistics/: агрегаты и группировки по каталогу."""
    # Сколько отзывов в каждом статусе: условная агрегация Count(filter=Q).
    status_stats = Review.objects.aggregate(
        total=Count("id"),
        published=Count("id", filter=Q(status=Review.Status.PUBLISHED)),
        pending=Count("id", filter=Q(status=Review.Status.PENDING)),
        hidden=Count("id", filter=Q(status=Review.Status.HIDDEN)),
    )
    # Оценки считаются только по опубликованным отзывам.
    summary = Review.objects.published().aggregate(
        reviews_count=Count("id"),
        positive_count=Count("id", filter=Q(is_positive=True)),
        average_score=Round(Avg("score"), 1),
        min_score=Min("score"),
        max_score=Max("score"),
    )
    summary["games_count"] = Game.objects.count()
    summary["categories_count"] = Category.objects.count()
    summary["users_count"] = User.objects.count()

    # Строим от Category и User, чтобы записи без отзывов не пропали.
    published_in_category = Q(games__reviews__status=Review.Status.PUBLISHED)
    category_stats = (
        Category.objects.annotate(
            games_count=Count("games", distinct=True),
            reviews_count=Count("games__reviews", filter=published_in_category),
            average_score=Round(
                Avg("games__reviews__score", filter=published_in_category),
                1,
            ),
        )
        .order_by("-games_count", "name")
        .values("name", "games_count", "reviews_count", "average_score")
    )
    published_by_user = Q(reviews__status=Review.Status.PUBLISHED)
    user_stats = (
        User.objects.annotate(
            user_name=F("name"),
            reviews_count=Count("reviews", filter=published_by_user),
            average_score=Coalesce(
                Round(Avg("reviews__score", filter=published_by_user), 1),
                Value(0.0),
            ),
        )
        .order_by("-reviews_count", "name")
        .values("user_name", "reviews_count", "average_score")
    )

    rated_games = Game.objects.with_rating().filter(reviews_count__gt=0)
    context = {
        "summary": summary,
        "status_stats": status_stats,
        "category_stats": category_stats,
        "user_stats": user_stats,
        # Условия на аннотации выполняются как HAVING.
        "popular_games": rated_games.filter(
            reviews_count__gte=POPULAR_MIN_REVIEWS,
            average_rating__gte=POPULAR_MIN_RATING,
        ).order_by("-average_rating", "title"),
        "popular_min_reviews": POPULAR_MIN_REVIEWS,
        "popular_min_rating": POPULAR_MIN_RATING,
        # Срез QuerySet превращается в LIMIT 3.
        "top_games": rated_games.order_by("-average_rating", "title")[
            :TOP_GAMES_LIMIT
        ],
        # Аналог NOT IN (SELECT game_id FROM reviews WHERE status = ...).
        "unreviewed_games": Game.objects.exclude(
            pk__in=Review.objects.published().values("game_id"),
        ).order_by("title"),
    }
    return render(request, "ratings/statistics.html", context)
