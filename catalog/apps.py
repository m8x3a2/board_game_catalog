"""Конфигурация приложения catalog."""

import re
from functools import lru_cache

from django.apps import AppConfig
from django.db.backends.signals import connection_created


def _lower(value):
    """Перевести строку в нижний регистр с учётом кириллицы."""
    return value.lower() if value is not None else None


@lru_cache(maxsize=256)
def _like_regex(pattern, escape):
    """Преобразовать шаблон LIKE (% и _) в регулярное выражение."""
    parts = []
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if escape and char == escape and index + 1 < len(pattern):
            parts.append(re.escape(pattern[index + 1]))
            index += 2
            continue
        if char == "%":
            parts.append(".*")
        elif char == "_":
            parts.append(".")
        else:
            parts.append(re.escape(char))
        index += 1
    return re.compile("".join(parts), re.IGNORECASE | re.DOTALL)


def _like(pattern, value, escape=None):
    """LIKE без учёта регистра и для латиницы, и для кириллицы."""
    if pattern is None or value is None:
        return None
    return _like_regex(pattern, escape).fullmatch(str(value)) is not None


def register_sqlite_functions(sender, connection, **kwargs):
    """Заменить LOWER() и LIKE SQLite на Python-версии для каждого соединения.

    Встроенные LOWER() и LIKE в SQLite меняют регистр только латиницы,
    поэтому без замены поиск «кар» не находит «Каркассон». В ПР7 для этого
    регистрировалась функция casefold(); в ORM используется Lower().
    Замена LIKE нужна для icontains, на котором основан поиск
    search_fields в административной панели.
    """
    if connection.vendor == "sqlite":
        raw = connection.connection
        raw.create_function("LOWER", 1, _lower, deterministic=True)
        raw.create_function("LIKE", 2, _like, deterministic=True)
        raw.create_function("LIKE", 3, _like, deterministic=True)


class CatalogConfig(AppConfig):
    """Настройки приложения каталога игр."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "catalog"
    verbose_name = "Каталог игр"

    def ready(self):
        """Подключить регистрацию функций SQLite к созданию соединения."""
        connection_created.connect(register_sqlite_functions)
