"""Django-модель приложения members: пользователь каталога.

Приложение названо members, а не users, чтобы не конфликтовать
с модулем users.py из ПР3. Модель User – пользователь предметной
области (автор отзывов), а не встроенная модель аутентификации Django.
"""

from django.db import models


class User(models.Model):
    """Пользователь, который оставляет отзывы об играх."""

    name = models.CharField(
        max_length=100,
        verbose_name="Имя пользователя",
    )

    class Meta:
        """Сортировка по умолчанию и названия модели для админ-панели."""

        ordering = ["name"]
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        """Текстовое представление в админ-панели и Django shell."""
        return self.name
