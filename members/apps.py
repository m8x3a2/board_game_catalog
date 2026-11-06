"""Конфигурация приложения members."""

from django.apps import AppConfig


class MembersConfig(AppConfig):
    """Настройки приложения пользователей каталога."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "members"
    verbose_name = "Пользователи каталога"
