"""Представления раздела отзывов и статистики.

Данные читаются из базы Django (db.sqlite3) через модели ORM; прямые
SQL-запросы ПР7 (sql/queries.sql) представления больше не используют.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.db.models import Avg, Count, F, Max, Min, Q, Value
from django.db.models.functions import Coalesce, Lower, Round
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from boardgames.utils import DataMixin
from catalog.models import Category, Game
from members.models import User

from .forms import DEFAULT_REVIEW_SORT, REVIEW_SORT_FIELDS, ReviewFilterForm, ReviewForm
from .models import Review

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

    return reviews_data.with_names().values(
        "id", "score", "comment", "game_title", "user_name",
    )


class ReviewListView(DataMixin, ListView):
    """Страница /reviews/: отзывы с фильтрами, поиском, сортировкой и страницами."""

    model = Review
    template_name = "ratings/review_list.html"
    context_object_name = "reviews"
    title_page = "Отзывы"
    ordering = REVIEW_SORT_FIELDS[DEFAULT_REVIEW_SORT]
    allow_empty = True
    extra_context = {"empty_message": "Отзывов пока нет."}

    def get_queryset(self):
        """Применить проверенные фильтры и порядок вывода отзывов."""
        self.filter_form = ReviewFilterForm(self.request.GET or None)
        filters = self.filter_form.cleaned_data if self.filter_form.is_valid() else {}
        ordering = REVIEW_SORT_FIELDS.get(filters.get("sort"), self.ordering)
        return _filter_reviews(filters).order_by(*ordering)

    def paginate_queryset(self, queryset, page_size):
        """Сохранить прежнюю обработку ошибочного номера страницы."""
        paginator = self.get_paginator(
            queryset, page_size, orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return paginator, page, page.object_list, page.has_other_pages()

    def get_context_data(self, **kwargs):
        """Передать форму и число найденных отзывов до разбивки на страницы."""
        context = super().get_context_data(**kwargs)
        context["form"] = self.filter_form
        context["review_count"] = context["paginator"].count
        return context


class ReviewDetailView(DataMixin, DetailView):
    """Показать опубликованный отзыв и связанные игру, категорию и автора."""

    model = Review
    queryset = Review.objects.published().select_related("game__category", "user")
    template_name = "ratings/review_detail.html"
    context_object_name = "review"
    pk_url_kwarg = "review_id"

    def get_context_data(self, **kwargs):
        """Включить идентификатор отзыва в заголовок страницы."""
        return super().get_context_data(title=f"Отзыв №{self.object.pk}", **kwargs)


class ReviewWriteMixin(
    DataMixin, LoginRequiredMixin, PermissionRequiredMixin, SuccessMessageMixin,
):
    """Общая форма, транзакция записи и переход к сохранённому отзыву."""

    model = Review
    form_class = ReviewForm
    template_name = "ratings/review_form.html"
    context_object_name = "review"
    login_url = "admin:login"
    http_method_names = ["get", "post"]

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """Выполнить проверку дубликата и запись в одной транзакции."""
        return super().post(request, *args, **kwargs)

    def get_success_url(self):
        """Вернуть адрес карточки после создания или редактирования."""
        return reverse("ratings:detail", kwargs={"review_id": self.object.pk})


class ReviewCreateView(ReviewWriteMixin, CreateView):
    """Опубликовать отзыв от имени автора, связанного с учётной записью."""

    title_page = "Новый отзыв"
    permission_required = "ratings.add_review"
    success_message = "Отзыв опубликован."

    def get_form_kwargs(self):
        """Передать в форму профиль текущей учётной записи."""
        kwargs = super().get_form_kwargs()
        kwargs["author"] = getattr(self.request.user, "catalog_profile", None)
        return kwargs

    def form_valid(self, form):
        """Назначить автора на сервере и сохранить отзыв."""
        form.instance.user = form.author
        return super().form_valid(form)


class ReviewUpdateView(ReviewWriteMixin, UpdateView):
    """Изменить опубликованный отзыв, сохранив автора и идентификатор."""

    queryset = Review.objects.published().select_related("user")
    pk_url_kwarg = "review_id"
    title_page = "Редактирование отзыва"
    permission_required = "ratings.change_review"
    success_message = "Отзыв обновлён."


@require_POST
@login_required(login_url="admin:login")
@permission_required("ratings.change_review", raise_exception=True)
def review_hide(request, review_id):
    """Скрыть отзыв и перенаправить пользователя к списку."""
    review = get_object_or_404(Review, pk=review_id)
    review.hide()
    messages.success(request, f"Отзыв №{review_id} скрыт.")
    return redirect("ratings:list")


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
