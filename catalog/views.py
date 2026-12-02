"""Представления раздела игр: список, карточка игры и подбор игр.

Данные читаются из базы Django (db.sqlite3) через модели ORM; прямые
SQL-запросы ПР7 (sql/queries.sql) представления больше не используют.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.db.models import Avg, Q
from django.db.models.functions import Lower, Round
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import DetailView

from boardgames.utils import DataMixin

from .forms import GameForm
from .models import Category, Game

# Разрешённые значения параметра sort и соответствующие поля order_by().
# Значение из URL не передаётся в order_by() напрямую.
GAME_SORT_FIELDS = {
    "title": ("title",),
    "year": ("-release_year", "title"),
    "rating": ("-average_rating", "title"),
    "category": ("category__name", "title"),
}
GAME_SORT_LABELS = {
    "title": "названию",
    "year": "году (сначала новые)",
    "rating": "средней оценке",
    "category": "категории",
}
DEFAULT_GAME_SORT = "title"


def _int_param(request, name, default=0):
    """Прочитать целое число из GET-параметра или вернуть значение по умолчанию."""
    try:
        return int(request.GET.get(name, default))
    except (TypeError, ValueError):
        return default


def games_with_rating():
    """Игры вместе с категорией (одним запросом), числом отзывов и оценкой."""
    return Game.objects.select_related("category").with_rating()


def games(request):
    """Страница /games/: список игр с сортировкой по выбранному полю."""
    sort = request.GET.get("sort", DEFAULT_GAME_SORT)
    if sort not in GAME_SORT_FIELDS:
        sort = DEFAULT_GAME_SORT
    context = {
        "games": games_with_rating().order_by(*GAME_SORT_FIELDS[sort]),
        "sort": sort,
        "sort_labels": GAME_SORT_LABELS,
    }
    return render(request, "catalog/game_list.html", context)


@login_required(login_url="admin:login")
@permission_required("catalog.add_game", raise_exception=True)
@require_http_methods(["GET", "POST"])
def game_create(request):
    """Показать форму добавления игры и сохранить её после проверки."""
    form = GameForm()
    if request.method == "POST":
        form = GameForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                game = form.save()
            messages.success(request, "Игра добавлена.")
            return redirect(game)
    return render(request, "catalog/game_form.html", {"form": form})


class GameDetailView(DataMixin, DetailView):
    """Страница /games/<slug>/: карточка игры с отзывами или код 404."""

    model = Game
    queryset = Game.objects.select_related("category")
    template_name = "catalog/game_detail.html"
    context_object_name = "game"

    def get_context_data(self, **kwargs):
        """Передать опубликованные отзывы игры и рассчитанную оценку."""
        game = self.object
        context = super().get_context_data(title=game.title, **kwargs)
        game_reviews = game.reviews.published().with_names().order_by("id")
        rating = game_reviews.aggregate(average=Round(Avg("score"), 1))
        average = rating["average"] or 0
        context.update(
            average=average,
            rating_label=game.rating_label(average),
            game_reviews=game_reviews,
        )
        return context


def game_redirect(request, game_id):
    """Старый адрес /games/<id>/: постоянное перенаправление на адрес со slug."""
    game = get_object_or_404(Game, pk=game_id)
    # redirect() получает адрес из game.get_absolute_url().
    return redirect(game, permanent=True)


def game_search(request):
    """Страница /games/search/: подбор игр по названию, категории, году и оценке."""
    query = request.GET.get("q", "").strip()
    category_id = _int_param(request, "category")
    year_from = _int_param(request, "year_from")
    min_rating = _int_param(request, "min_rating")
    submitted = bool(request.GET)
    found_games = Game.objects.none()
    if submitted:
        found_games = games_with_rating()
        if query:
            # Поиск по части названия или категории без учёта регистра.
            found_games = found_games.annotate(
                title_lower=Lower("title"),
                category_lower=Lower("category__name"),
            ).filter(
                Q(title_lower__contains=query.lower())
                | Q(category_lower__contains=query.lower()),
            )
        if category_id:
            found_games = found_games.filter(category_id=category_id)
        if year_from:
            found_games = found_games.filter(release_year__gte=year_from)
        if min_rating:
            # Условие на аннотацию выполняется как HAVING после GROUP BY.
            found_games = found_games.filter(average_rating__gte=min_rating)
        found_games = found_games.order_by("-average_rating", "title")
    context = {
        "categories": Category.objects.order_by("name"),
        "games": found_games,
        "submitted": submitted,
        "query": query,
        "category_id": category_id,
        "year_from": year_from or "",
        "min_rating": min_rating,
        "rating_choices": range(0, 11),
    }
    return render(request, "catalog/game_search.html", context)
