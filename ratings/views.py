"""View-функции раздела отзывов: список, отдельный отзыв и статистика.

Данные читаются из базы Django (db.sqlite3) через модели ORM; прямые
SQL-запросы ПР7 (sql/queries.sql) представления больше не используют.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, F, Max, Min, Q, Value
from django.db.models.functions import Coalesce, Lower, Round
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from catalog.models import Category, Game
from members.models import User

from .forms import DEFAULT_REVIEW_SORT, REVIEW_SORT_FIELDS, ReviewFilterForm, ReviewForm
from .models import Review

REVIEWS_PER_PAGE = 5

POPULAR_MIN_REVIEWS = 2
POPULAR_MIN_RATING = 8
TOP_GAMES_LIMIT = 3


def _filter_reviews(filters):
    reviews_data = Review.objects.published()
    if filters.get("category"):
        reviews_data = reviews_data.filter(game__category=filters["category"])
    if filters.get("user"):
        reviews_data = reviews_data.filter(user=filters["user"])
    if filters.get("min_score") is not None:
        reviews_data = reviews_data.filter(score__gte=filters["min_score"])
    if filters.get("with_comment"):
        reviews_data = reviews_data.exclude(comment="")
    if filters.get("q"):
        # Поиск по нескольким полям: комментарий, название игры, имя автора.
        text = filters["q"].lower()
        reviews_data = reviews_data.annotate(
            comment_lower=Lower("comment"),
            game_lower=Lower("game__title"),
            user_lower=Lower("user__name"),
        ).filter(
            Q(comment_lower__contains=text)
            | Q(game_lower__contains=text)
            | Q(user_lower__contains=text),
        )

    sort = filters.get("sort") or DEFAULT_REVIEW_SORT
    return (
        reviews_data.with_names()
        .order_by(*REVIEW_SORT_FIELDS[sort])
        .values("id", "score", "comment", "game_title", "user_name")
    )


def reviews(request):
    """Страница /reviews/: отзывы с фильтрами, поиском, сортировкой и страницами."""
    form = ReviewFilterForm(request.GET or None)
    reviews_data = _filter_reviews(form.cleaned_data if form.is_valid() else {})
    paginator = Paginator(reviews_data, REVIEWS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "reviews": page_obj,
        "page_obj": page_obj,
        "form": form,
    }
    return render(request, "ratings/review_list.html", context)


def _review_form(request, review_id=None):
    review = None
    if review_id is not None:
        review = get_object_or_404(Review.objects.published(), pk=review_id)
    data = request.POST if request.method == "POST" else None
    form = ReviewForm(data, instance=review)
    if form.is_valid():
        saved = form.save()
        text = "Отзыв обновлён." if review else "Отзыв опубликован."
        messages.success(request, text)
        return redirect("ratings:detail", review_id=saved.pk)
    context = {"form": form, "editing": review is not None}
    return render(request, "ratings/review_form.html", context)


@login_required(login_url="admin:login")
@permission_required("ratings.add_review", raise_exception=True)
@require_http_methods(["GET", "POST"])
def review_create(request):
    """Показать форму нового отзыва или опубликовать проверенную запись."""
    if request.method == "POST":
        with transaction.atomic():
            return _review_form(request)
    return _review_form(request)


@login_required(login_url="admin:login")
@permission_required("ratings.change_review", raise_exception=True)
@require_http_methods(["GET", "POST"])
def review_edit(request, review_id):
    """Показать форму существующего отзыва или применить изменения."""
    if request.method == "POST":
        with transaction.atomic():
            return _review_form(request, review_id)
    return _review_form(request, review_id)


@require_POST
@login_required(login_url="admin:login")
@permission_required("ratings.change_review", raise_exception=True)
def review_hide(request, review_id):
    """Скрыть отзыв и перенаправить пользователя к списку."""
    review = get_object_or_404(Review, pk=review_id)
    review.hide()
    messages.success(request, f"Отзыв №{review_id} скрыт.")
    return redirect("ratings:list")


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
