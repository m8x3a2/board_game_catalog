"""Тесты страниц раздела игр."""

from django.test import SimpleTestCase
from django.urls import reverse

from db.testing import temporary_database


class CatalogTests(SimpleTestCase):
    """Проверка страниц /games/, /games/<id>/ и /games/search/."""

    def test_named_urls(self):
        """Именованные маршруты пространства имён catalog строят адреса."""
        self.assertEqual(reverse("catalog:list"), "/games/")
        self.assertEqual(reverse("catalog:detail", args=[1]), "/games/1/")
        self.assertEqual(reverse("catalog:search"), "/games/search/")

    def test_games_list(self):
        """Список игр строится по данным таблиц games, categories, reviews."""
        response = self.client.get(reverse("catalog:list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/game_list.html")
        self.assertTemplateUsed(response, "catalog/includes/game_card.html")
        self.assertContains(response, "Каркассон")
        self.assertContains(response, 'href="/games/1/"')
        self.assertContains(response, "Всего игр: 8")
        self.assertContains(response, 'href="/games/search/"')

    def test_empty_games_list(self):
        """При пустой таблице games выводится сообщение из {% empty %}."""
        with temporary_database():
            response = self.client.get(reverse("catalog:list"))
        self.assertContains(response, "В каталоге пока нет игр.")

    def test_game_detail(self):
        """Карточка игры показывает категорию, рейтинг и отзывы (JOIN)."""
        response = self.client.get(reverse("catalog:detail", args=[1]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/game_detail.html")
        self.assertContains(response, "Стратегия")
        self.assertContains(response, "8,5/10")
        self.assertContains(response, "Отличная механика")
        self.assertContains(response, "Мария")

    def test_game_without_reviews(self):
        """Игра без отзывов получает оценку 0 и сообщение «Отзывов пока нет»."""
        response = self.client.get(reverse("catalog:detail", args=[8]))
        self.assertContains(response, "Остров духов")
        self.assertContains(response, "Пока нет оценок")
        self.assertContains(response, "Отзывов пока нет.")

    def test_missing_game_returns_404(self):
        """Несуществующая игра возвращает код 404 и сообщение шаблона."""
        response = self.client.get("/games/999/")
        self.assertContains(response, "Игра не найдена", status_code=404)
        self.assertTemplateUsed(response, "catalog/game_detail.html")

    def test_search_form_without_parameters(self):
        """Без параметров показывается только форма подбора."""
        response = self.client.get(reverse("catalog:search"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/game_search.html")
        self.assertContains(response, "Стратегия")
        self.assertNotContains(response, "Найдено игр")

    def test_search_by_title_ignores_case(self):
        """Поиск по части названия не зависит от регистра кириллицы."""
        response = self.client.get(reverse("catalog:search"), {"q": "кАр"})
        self.assertContains(response, "Найдено игр: 1")
        self.assertContains(response, "Каркассон")

    def test_search_by_several_conditions(self):
        """Категория, год и минимальная оценка сужают результат."""
        response = self.client.get(
            reverse("catalog:search"),
            {"category": 1, "year_from": 1990, "min_rating": 8},
        )
        self.assertContains(response, "Найдено игр: 1")
        self.assertContains(response, "Каркассон")
        self.assertNotContains(response, "Колонизаторы")

    def test_search_without_results(self):
        """Пустой результат запроса – не ошибка, а сообщение для пользователя."""
        response = self.client.get(reverse("catalog:search"), {"q": "шахматы"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "По заданным условиям игры не найдены.")

    def test_search_value_is_not_sql(self):
        """Ввод пользователя передаётся параметром и не меняет SQL-запрос."""
        response = self.client.get(
            reverse("catalog:search"),
            {"q": "' OR 1=1 --", "year_from": "abc"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Найдено игр: 0")
