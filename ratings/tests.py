"""Тесты страниц раздела отзывов и статистики."""

from django.test import SimpleTestCase
from django.urls import reverse

from db.testing import temporary_database


class RatingsTests(SimpleTestCase):
    """Проверка страниц /reviews/, /reviews/<id>/ и /reviews/statistics/."""

    def test_named_urls(self):
        """Именованные маршруты пространства имён ratings строят адреса."""
        self.assertEqual(reverse("ratings:list"), "/reviews/")
        self.assertEqual(reverse("ratings:detail", args=[1]), "/reviews/1/")
        self.assertEqual(reverse("ratings:statistics"), "/reviews/statistics/")

    def test_reviews_list(self):
        """Список отзывов строится JOIN-запросом к reviews, games, users."""
        response = self.client.get(reverse("ratings:list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "ratings/review_list.html")
        self.assertTemplateUsed(response, "ratings/includes/review_item.html")
        self.assertContains(response, 'href="/reviews/1/"')
        self.assertContains(response, "Каркассон – Мария")
        self.assertContains(response, "Всего отзывов: 12")

    def test_empty_reviews_list(self):
        """При пустой таблице reviews выводится сообщение из {% empty %}."""
        with temporary_database():
            response = self.client.get(reverse("ratings:list"))
        self.assertContains(response, "Отзывов пока нет.")

    def test_review_detail(self):
        """Отзыв показывает связанные игру, категорию и пользователя."""
        response = self.client.get(reverse("ratings:detail", args=[1]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "ratings/review_detail.html")
        self.assertContains(response, "Каркассон")
        self.assertContains(response, "Стратегия")
        self.assertContains(response, 'href="/games/1/"')
        self.assertContains(response, "9/10")

    def test_missing_review_returns_404(self):
        """Несуществующий отзыв возвращает код 404."""
        response = self.client.get("/reviews/999/")
        self.assertContains(response, "Отзыв не найден", status_code=404)

    def test_statistics(self):
        """Статистика показывает агрегаты, группировки и HAVING-отбор."""
        response = self.client.get(reverse("ratings:statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "ratings/statistics.html")
        self.assertContains(response, "8,2")
        self.assertContains(response, "Пандемия")
        self.assertContains(response, "Остров духов")
        self.assertContains(response, "Дмитрий")
        self.assertEqual(len(response.context["popular_games"]), 3)
        self.assertEqual(len(response.context["category_stats"]), 5)

    def test_statistics_on_empty_database(self):
        """Статистика пустой базы открывается без ошибок."""
        with temporary_database():
            response = self.client.get(reverse("ratings:statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Оценок пока нет.")
