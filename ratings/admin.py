"""Регистрация модели отзыва в админ-панели."""

from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Список записей модели Review в админ-панели."""

    list_display = ("id", "game", "user", "score")
    list_filter = ("score", "game__category")
    list_select_related = ("game", "user")
    search_fields = ("comment", "game__title", "user__name")
