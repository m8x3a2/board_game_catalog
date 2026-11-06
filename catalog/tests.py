"""Тесты моделей и страниц раздела игр."""

from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import Category, Game


class CatalogModelTests(TestCase):
    """Проверка моделей Category и Game и связи между ними."""

    fixtures = ["board_games"]

    def test_game_category_relation(self):
        """Игра ссылается на категорию, категория видит игры через related_name."""
        game = Game.objects.select_related("category").get(pk=1)
        self.assertEqual(game.category.name, "Стратегия")
        self.assertIn(game, game.category.games.all())

    def test_category_with_games_is_protected(self):
        """Категорию с играми нельзя удалить (on_delete=PROTECT)."""
        with self.assertRaises(ProtectedError):
            Category.objects.get(pk=1).delete()

    def test_with_rating_keeps_games_without_reviews(self):
        """Игра без отзывов остаётся в выборке с оценкой 0."""
        game = Game.objects.with_rating().get(pk=8)
        self.assertEqual(game.reviews_count, 0)
        self.assertEqual(game.average_rating, 0)


class CatalogTests(TestCase):
    """Проверка страниц /games/, /games/<id>/ и /games/search/."""

    fixtures = ["board_games"]

    def test_named_urls(self):
        """Именованные маршруты пространства имён catalog строят адреса."""
        self.assertEqual(reverse("catalog:list"), "/games/")
        self.assertEqual(reverse("catalog:detail", args=[1]), "/games/1/")
        self.assertEqual(reverse("catalog:search"), "/games/search/")

    def test_games_list(self):
        """Список игр строится ORM-запросом с аннотациями."""
        response = self.client.get(reverse("catalog:list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/game_list.html")
        self.assertTemplateUsed(response, "catalog/includes/game_card.html")
        self.assertContains(response, "Каркассон")
        self.assertContains(response, 'href="/games/1/"')
        self.assertContains(response, "Всего игр: 8")
        self.assertContains(response, 'href="/games/search/"')

    def test_games_sorting(self):
        """Сортировка выбирается из словаря, неизвестное значение игнорируется."""
        url = reverse("catalog:list")
        by_rating = list(self.client.get(url, {"sort": "rating"}).context["games"])
        ratings = [game.average_rating for game in by_rating]
        self.assertEqual(ratings, sorted(ratings, reverse=True))
        by_year = list(self.client.get(url, {"sort": "year"}).context["games"])
        self.assertGreaterEqual(by_year[0].release_year, by_year[-1].release_year)
        response = self.client.get(url, {"sort": "drop table"})
        self.assertEqual(response.context["sort"], "title")

    def test_game_detail(self):
        """Карточка игры показывает категорию, рейтинг и отзывы."""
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
        """Несуществующая игра: get_object_or_404 возвращает код 404."""
        response = self.client.get("/games/999/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "homepage/404.html")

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

    def test_search_by_category_name(self):
        """Строка поиска сравнивается и с названием категории."""
        response = self.client.get(reverse("catalog:search"), {"q": "кооператив"})
        self.assertContains(response, "Пандемия")
        self.assertNotContains(response, "Каркассон")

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

    def test_search_ignores_incorrect_values(self):
        """Некорректные значения не ломают страницу и не меняют запрос."""
        response = self.client.get(
            reverse("catalog:search"),
            {"q": "' OR 1=1 --", "year_from": "abc"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Найдено игр: 0")


class EmptyCatalogTests(TestCase):
    """Страницы игр на пустой базе (без fixture)."""

    def test_empty_games_list(self):
        """При пустой таблице игр выводится сообщение из {% empty %}."""
        response = self.client.get(reverse("catalog:list"))
        self.assertContains(response, "В каталоге пока нет игр.")
