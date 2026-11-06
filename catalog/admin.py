"""Регистрация моделей каталога в админ-панели."""

from django.contrib import admin

from .models import Category, Game


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Список записей модели Category в админ-панели."""

    list_display = ("id", "name", "description")
    search_fields = ("name",)


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    """Список записей модели Game в админ-панели."""

    list_display = ("id", "title", "category", "release_year")
    list_filter = ("category",)
    list_select_related = ("category",)
    search_fields = ("title",)
