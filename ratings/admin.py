"""Настройка административной панели для отзывов."""

from django.contrib import admin, messages

from .models import Review


@admin.display(description="Положительный", boolean=True)
def positive(obj):
    """Значок «да/нет» для вычисляемого базой поля is_positive.

    GeneratedField админ-панель не распознаёт как BooleanField,
    поэтому значение выводится функцией с параметром boolean=True.
    """
    return obj.is_positive


class PositiveListFilter(admin.SimpleListFilter):
    """Фильтр по вычисляемому признаку is_positive с подписями «Да/Нет»."""

    title = "положительный (оценка от 7)"
    parameter_name = "positive"

    def lookups(self, request, model_admin):
        """Варианты фильтра на боковой панели."""
        return (("yes", "Да"), ("no", "Нет"))

    def queryset(self, request, queryset):
        """Отобрать отзывы по значению столбца is_positive."""
        if self.value() == "yes":
            return queryset.filter(is_positive=True)
        if self.value() == "no":
            return queryset.filter(is_positive=False)
        return queryset


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Список отзывов: связанные объекты, статус, поиск, фильтры и действия."""

    list_display = (
        "id",
        "game",
        "game_category",
        "user",
        "score",
        positive,
        "status",
    )
    list_display_links = ("id",)
    # Поиск по тексту отзыва и по полям связанных моделей.
    search_fields = ("comment", "game__title", "user__name")
    list_filter = ("status", PositiveListFilter, "score", "game__category")
    ordering = ("-id",)
    list_per_page = 20
    # Игра, её категория и автор загружаются одним запросом с JOIN.
    list_select_related = ("game__category", "user")
    readonly_fields = ("id", positive)
    # Выбор игры и пользователя с поиском по мере ввода.
    autocomplete_fields = ("game", "user")
    actions = ("hide_reviews", "publish_reviews")

    @admin.display(description="Категория", ordering="game__category__name")
    def game_category(self, obj):
        """Категория игры отзыва (поле связанной модели второго уровня)."""
        return obj.game.category

    @admin.action(description="Скрыть выбранные отзывы")
    def hide_reviews(self, request, queryset):
        """Скрыть отзывы методом модели hide(): записи остаются в базе."""
        count = 0
        for review in queryset:
            review.hide()
            count += 1
        self.message_user(request, f"Скрыто отзывов: {count}.", messages.SUCCESS)

    @admin.action(description="Опубликовать выбранные отзывы")
    def publish_reviews(self, request, queryset):
        """Опубликовать отзывы одним запросом UPDATE (без вызова save())."""
        updated = queryset.update(status=Review.Status.PUBLISHED)
        self.message_user(
            request,
            f"Опубликовано отзывов: {updated}.",
            messages.SUCCESS,
        )
