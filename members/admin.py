"""Настройка административной панели для пользователей каталога."""

from django.contrib import admin
from django.db.models import Count

from ratings.admin import positive
from ratings.models import Review

from .models import User


class UserReviewInline(admin.TabularInline):
    """Отзывы пользователя в виде таблицы на странице пользователя."""

    model = Review
    fields = ("game", "score", "status", positive)
    readonly_fields = (positive,)
    autocomplete_fields = ("game",)
    extra = 0
    can_delete = False
    show_change_link = True


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Список пользователей каталога (не учётных записей Django)."""

    list_display = ("id", "name", "reviews_total")
    list_display_links = ("name",)
    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 20
    readonly_fields = ("id",)
    autocomplete_fields = ("account",)
    inlines = (UserReviewInline,)

    def get_queryset(self, request):
        """Посчитать отзывы каждого пользователя одним запросом."""
        return super().get_queryset(request).annotate(
            reviews_total=Count("reviews"),
        )

    @admin.display(description="Отзывов", ordering="reviews_total")
    def reviews_total(self, obj):
        """Число всех отзывов пользователя, включая скрытые."""
        return obj.reviews_total
