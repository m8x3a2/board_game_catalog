"""Регистрация модели пользователя в админ-панели."""

from django.contrib import admin

from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Список записей модели User в админ-панели."""

    list_display = ("id", "name")
    search_fields = ("name",)
