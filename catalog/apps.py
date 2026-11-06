"""Конфигурация приложения catalog."""

from django.apps import AppConfig
from django.db.backends.signals import connection_created


def _lower(value):
    """Перевести строку в нижний регистр с учётом кириллицы."""
    return value.lower() if value is not None else None


def register_sqlite_lower(sender, connection, **kwargs):
    """Заменить LOWER() SQLite на Python-версию для каждого соединения.

    Встроенные LOWER() и LIKE в SQLite меняют регистр только латиницы,
    поэтому без замены поиск «кар» не находит «Каркассон». В ПР7 для этого
    регистрировалась функция casefold(); в ORM используется Lower().
    """
    if connection.vendor == "sqlite":
        connection.connection.create_function(
            "LOWER", 1, _lower, deterministic=True,
        )


class CatalogConfig(AppConfig):
    """Настройки приложения каталога игр."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "catalog"
    verbose_name = "Каталог игр"

    def ready(self):
        """Подключить регистрацию LOWER() к созданию соединения с базой."""
        connection_created.connect(register_sqlite_lower)
