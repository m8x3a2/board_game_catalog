"""Настройка административной панели для категорий и игр."""

from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from ratings.admin import positive
from ratings.models import Review

from .models import Category, Game


class GameInline(admin.TabularInline):
    """Игры категории в виде таблицы на странице категории."""

    model = Game
    fields = ("title", "release_year")
    extra = 0
    # Удаление игры удалит и её отзывы, поэтому из категории оно недоступно.
    can_delete = False
    # Ссылка на полную карточку игры из строки таблицы.
    show_change_link = True


class GameReviewInline(admin.TabularInline):
    """Отзывы игры в виде таблицы на странице игры."""

    model = Review
    fields = ("user", "score", "status", positive, "comment")
    # Вычисляемое базой поле нельзя редактировать.
    readonly_fields = (positive,)
    # Поиск пользователя по мере ввода вместо длинного списка выбора.
    autocomplete_fields = ("user",)
    extra = 0
    # Отзыв скрывается сменой статуса, а не удаляется из карточки игры.
    can_delete = False
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Список категорий: число игр, поиск и игры категории на её странице."""

    list_display = ("id", "name", "games_total", "description")
    list_display_links = ("name",)
    search_fields = ("name", "description")
    ordering = ("name",)
    list_per_page = 20
    readonly_fields = ("id",)
    inlines = (GameInline,)

    def get_queryset(self, request):
        """Посчитать игры каждой категории одним запросом (annotate)."""
        return super().get_queryset(request).annotate(games_total=Count("games"))

    @admin.display(description="Игр", ordering="games_total")
    def games_total(self, obj):
        """Количество игр категории из аннотации games_total."""
        return obj.games_total


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    """Список игр: столбцы, поиск, фильтры, рейтинг и отзывы игры."""

    list_display = (
        "id",
        "title",
        "category",
        "release_year",
        "reviews_total",
        "rating",
        "site_link",
    )
    list_display_links = ("title",)
    # Год выпуска можно поправить прямо в таблице, не открывая карточку.
    list_editable = ("release_year",)
    list_filter = ("category", "release_year")
    # Поиск по полю связанной модели через двойное подчёркивание.
    search_fields = ("title", "category__name")
    ordering = ("title",)
    list_per_page = 20
    # Категория загружается тем же запросом (JOIN), без запроса на строку.
    list_select_related = ("category",)
    readonly_fields = ("id", "slug")
    inlines = (GameReviewInline,)
    # Ссылка «Смотреть на сайте» строится через Game.get_absolute_url().
    view_on_site = True

    def get_queryset(self, request):
        """Добавить число опубликованных отзывов и среднюю оценку игры."""
        return super().get_queryset(request).with_rating()

    @admin.display(description="Отзывов", ordering="reviews_count")
    def reviews_total(self, obj):
        """Число опубликованных отзывов из аннотации with_rating()."""
        return obj.reviews_count

    @admin.display(description="Средняя оценка", ordering="average_rating")
    def rating(self, obj):
        """Средняя оценка игры (аннотация average_rating)."""
        return obj.average_rating

    @admin.display(description="Страница на сайте")
    def site_link(self, obj):
        """Ссылка на публичную карточку игры (адрес из get_absolute_url())."""
        return format_html(
            '<a href="{}" target="_blank">Открыть</a>',
            obj.get_absolute_url(),
        )
