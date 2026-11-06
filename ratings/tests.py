"""Тесты модели отзыва и страниц раздела отзывов и статистики."""

from django.db import IntegrityError
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from catalog.models import Game
from members.models import User

from .models import Review


class ReviewModelTests(TestCase):
    """Проверка модели Review: связи, CRUD и ограничения."""

    fixtures = ["board_games"]

    def test_crud_operations(self):
        """Создание, чтение, изменение и удаление отзыва через ORM."""
        review = Review.objects.create(
            game_id=8, user_id=1, score=7, comment="Проверка",
        )
        self.assertEqual(Game.objects.get(pk=8).reviews.count(), 1)
        review.score = 9
        review.save()
        self.assertEqual(Review.objects.get(pk=review.pk).score, 9)
        review.delete()
        self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_reverse_relations(self):
        """Отзывы доступны со стороны игры и пользователя (related_name)."""
        user = User.objects.get(pk=1)
        self.assertEqual(
            user.reviews.count(),
            Review.objects.filter(user=user).count(),
        )
        self.assertTrue(all(r.user_id == 1 for r in user.reviews.all()))

    def test_delete_game_cascades_reviews(self):
        """Удаление игры удаляет её отзывы (on_delete=CASCADE)."""
        Game.objects.get(pk=1).delete()
        self.assertFalse(Review.objects.filter(game_id=1).exists())

    def test_user_with_reviews_is_protected(self):
        """Пользователя с отзывами удалить нельзя (on_delete=PROTECT)."""
        with self.assertRaises(ProtectedError):
            User.objects.get(pk=1).delete()

    def test_score_check_constraint(self):
        """Оценка вне диапазона 0–10 отклоняется базой данных."""
        with self.assertRaises(IntegrityError):
            Review.objects.create(game_id=1, user_id=1, score=11)


class RatingsTests(TestCase):
    """Проверка страниц /reviews/, /reviews/<id>/ и /reviews/statistics/."""

    fixtures = ["board_games"]

    def test_named_urls(self):
        """Именованные маршруты пространства имён ratings строят адреса."""
        self.assertEqual(reverse("ratings:list"), "/reviews/")
        self.assertEqual(reverse("ratings:detail", args=[1]), "/reviews/1/")
        self.assertEqual(reverse("ratings:statistics"), "/reviews/statistics/")

    def test_reviews_list(self):
        """Список отзывов: названия игр и авторов из связанных моделей."""
        response = self.client.get(reverse("ratings:list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "ratings/review_list.html")
        self.assertTemplateUsed(response, "ratings/includes/review_item.html")
        self.assertContains(response, 'href="/reviews/1/"')
        self.assertContains(response, "Каркассон – Мария")
        self.assertContains(response, "Всего отзывов: 12")

    def test_pagination(self):
        """По 5 отзывов на странице, некорректный номер – первая страница."""
        url = reverse("ratings:list")
        response = self.client.get(url)
        self.assertEqual(len(response.context["reviews"]), 5)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 3)
        last_page = self.client.get(url, {"page": 3})
        self.assertEqual(len(last_page.context["reviews"]), 2)
        wrong_page = self.client.get(url, {"page": "abc"})
        self.assertEqual(wrong_page.context["page_obj"].number, 1)

    def test_pagination_keeps_parameters(self):
        """Ссылки на страницы сохраняют фильтры и сортировку."""
        response = self.client.get(reverse("ratings:list"), {"sort": "score"})
        self.assertContains(response, "?sort=score&amp;page=2")

    def test_filters(self):
        """Фильтры по категории игры, пользователю и оценке сужают выборку."""
        url = reverse("ratings:list")
        response = self.client.get(url, {"category": 1, "min_score": 9})
        expected = Review.objects.filter(game__category_id=1, score__gte=9).count()
        self.assertEqual(response.context["page_obj"].paginator.count, expected)
        response = self.client.get(url, {"user": 1})
        self.assertEqual(
            response.context["page_obj"].paginator.count,
            Review.objects.filter(user_id=1).count(),
        )

    def test_search_and_exclude(self):
        """Поиск по нескольким полям и исключение отзывов без комментария."""
        url = reverse("ratings:list")
        response = self.client.get(url, {"q": "мАРИя"})
        names = {review["user_name"] for review in response.context["reviews"]}
        self.assertEqual(names, {"Мария"})
        response = self.client.get(url, {"with_comment": "1"})
        self.assertEqual(
            response.context["page_obj"].paginator.count,
            Review.objects.exclude(comment="").count(),
        )

    def test_sorting(self):
        """Сортировка по оценке: первая запись имеет максимальную оценку."""
        response = self.client.get(reverse("ratings:list"), {"sort": "score"})
        self.assertEqual(response.context["reviews"][0]["score"], 10)

    def test_incorrect_score_shows_error(self):
        """Некорректная оценка в запросе – сообщение, а не ошибка сервера."""
        response = self.client.get(reverse("ratings:list"), {"min_score": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Оценка должна быть числом от 0 до 10.")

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
        self.assertEqual(response.status_code, 404)

    def test_statistics(self):
        """Статистика: aggregate(), annotate(), HAVING, срез и exclude()."""
        response = self.client.get(reverse("ratings:statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "ratings/statistics.html")
        self.assertContains(response, "8,2")
        self.assertContains(response, "Пандемия")
        self.assertContains(response, "Остров духов")
        self.assertContains(response, "Дмитрий")
        self.assertEqual(len(response.context["popular_games"]), 3)
        self.assertEqual(len(response.context["category_stats"]), 5)
        self.assertEqual(len(response.context["top_games"]), 3)


class EmptyRatingsTests(TestCase):
    """Страницы отзывов на пустой базе (без fixture)."""

    def test_empty_reviews_list(self):
        """При пустой таблице отзывов выводится сообщение из {% empty %}."""
        response = self.client.get(reverse("ratings:list"))
        self.assertContains(response, "Отзывов пока нет.")

    def test_statistics_on_empty_database(self):
        """Статистика пустой базы открывается без ошибок."""
        response = self.client.get(reverse("ratings:statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Оценок пока нет.")
