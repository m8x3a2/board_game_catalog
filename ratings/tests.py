"""Тесты модели отзыва и страниц раздела отзывов и статистики."""

from django.contrib.auth.models import User as AuthUser
from django.contrib.auth.models import Permission
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.test import Client, TestCase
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


class ReviewStatusTests(TestCase):
    """Статусы отзыва (TextChoices), менеджер и вычисляемое поле."""

    fixtures = ["board_games"]

    def setUp(self):
        """Скрыть один отзыв и отправить другой на модерацию."""
        Review.objects.get(pk=1).hide()
        Review.objects.filter(pk=2).update(status=Review.Status.PENDING)

    def login_admin(self):
        """Войти суперпользователем Django."""
        admin = AuthUser.objects.create_superuser("admin", "", "test-pass-1")
        self.client.force_login(admin)

    def test_manager_methods(self):
        """published(), pending(), hidden() делят все отзывы без пересечений."""
        self.assertEqual(Review.objects.count(), 12)
        self.assertEqual(Review.objects.published().count(), 10)
        self.assertEqual(Review.objects.pending().count(), 1)
        self.assertEqual(Review.objects.hidden().count(), 1)
        # Оба изменённых отзыва относятся к игре 1, у игры 3 все опубликованы.
        self.assertEqual(Review.objects.published().for_game(1).count(), 0)
        self.assertEqual(
            Review.objects.published().for_game(3).count(),
            Review.objects.filter(game_id=3).count(),
        )

    def test_related_manager_has_methods(self):
        """Методы QuerySet доступны и через обратную связь game.reviews."""
        game = Game.objects.get(pk=1)
        ids = game.reviews.published().values_list("id", flat=True)
        self.assertNotIn(1, ids)

    def test_publish_returns_review(self):
        """Метод publish() возвращает скрытый отзыв на сайт."""
        Review.objects.get(pk=1).publish()
        self.assertTrue(Review.objects.published().filter(pk=1).exists())

    def test_is_positive_is_generated_by_database(self):
        """is_positive пересчитывается базой при изменении оценки."""
        review = Review.objects.create(game_id=8, user_id=1, score=9)
        review.refresh_from_db()
        self.assertTrue(review.is_positive)
        review.score = 3
        review.save()
        review.refresh_from_db()
        self.assertFalse(review.is_positive)

    def test_site_shows_only_published(self):
        """Список и карточка отзыва не показывают скрытые и непроверенные."""
        response = self.client.get(reverse("ratings:list"))
        self.assertContains(response, "Всего отзывов: 10")
        self.assertEqual(self.client.get("/reviews/1/").status_code, 404)
        self.assertEqual(self.client.get("/reviews/2/").status_code, 404)

    def test_statistics_by_status(self):
        """Статистика считает отзывы каждого статуса отдельно."""
        response = self.client.get(reverse("ratings:statistics"))
        stats = response.context["status_stats"]
        self.assertEqual(
            (stats["total"], stats["published"], stats["pending"], stats["hidden"]),
            (12, 10, 1, 1),
        )
        self.assertEqual(response.context["summary"]["reviews_count"], 10)

    def test_admin_actions(self):
        """Действия админ-панели скрывают и публикуют выбранные отзывы."""
        self.login_admin()
        url = reverse("admin:ratings_review_changelist")
        self.client.post(url, {"action": "hide_reviews", "_selected_action": [3, 4]})
        self.assertEqual(Review.objects.hidden().count(), 3)
        response = self.client.post(
            url,
            {"action": "publish_reviews", "_selected_action": [1, 2, 3, 4]},
            follow=True,
        )
        self.assertContains(response, "Опубликовано отзывов: 4.")
        self.assertEqual(Review.objects.published().count(), 12)

    def test_admin_filter_by_status(self):
        """Фильтр списка отзывов в админ-панели по статусу."""
        self.login_admin()
        response = self.client.get(
            reverse("admin:ratings_review_changelist"), {"status__exact": "hidden"},
        )
        self.assertEqual(response.context["cl"].result_count, 1)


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
        self.assertContains(response, 'href="/games/karkasson-1/"')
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


class ReviewFormTests(TestCase):
    """Проверка фильтра, валидации и изменения отзывов через сайт."""

    fixtures = ["board_games"]

    @classmethod
    def setUpTestData(cls):
        """Создать модератора с правами на отзывы."""
        cls.moderator = AuthUser.objects.create_user("form-moderator", is_staff=True)
        cls.moderator.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="ratings",
            codename__in=["add_review", "change_review"],
        ))
        cls.review = Review.objects.get(pk=1)
        User.objects.filter(pk=cls.review.user_id).update(account=cls.moderator)

    def setUp(self):
        """Войти под модератором и подготовить данные формы."""
        self.client.force_login(self.moderator)
        self.create_url = reverse("ratings:create")
        self.edit_url = reverse("ratings:edit", args=[self.review.pk])
        self.hide_url = reverse("ratings:hide", args=[self.review.pk])
        self.data = {
            "game": self.review.game_id,
            "score": 0, "comment": "Новый комментарий.",
        }

    def test_edit_updates_original_without_self_conflict(self):
        """Изменить существующий отзыв, сохранив его идентификатор."""
        form = self.client.get(self.edit_url).context["form"]
        self.assertEqual(form.initial["score"], self.review.score)
        self.assertRedirects(
            self.client.post(self.edit_url, self.data),
            reverse("ratings:detail", args=[self.review.pk]),
        )
        self.review.refresh_from_db()
        self.assertEqual(self.review.score, 0)
        self.assertEqual(self.review.comment, self.data["comment"])
        self.assertEqual(Review.objects.count(), 12)

    def test_invalid_field_values_are_preserved_without_saving(self):
        """Оставить введённый комментарий в форме при ошибке оценки."""
        response = self.client.post(self.edit_url, {**self.data, "score": 11})
        form = response.context["form"]
        self.assertIn("score", form.errors)
        self.assertEqual(form["comment"].value(), self.data["comment"])
        self.assertEqual(Review.objects.get(pk=self.review.pk).score, self.review.score)

    def test_conflict_with_other_published_review_blocks_edit(self):
        """Отклонить перенос отзыва на уже занятую пару игры и автора."""
        other = Review.objects.published().filter(user=self.review.user).exclude(
            game=self.review.game,
        ).first()
        response = self.client.post(
            self.edit_url, {**self.data, "game": other.game_id},
        )
        self.assertTrue(response.context["form"].non_field_errors())
        self.review.refresh_from_db()
        self.assertNotEqual((self.review.game_id, self.review.user_id), (
            other.game_id, other.user_id,
        ))

    def test_create_uses_account_profile_and_ignores_submitted_author(self):
        """Присвоить автора из учётной записи, игнорируя лишнее поле POST."""
        game = Game.objects.exclude(reviews__user=self.review.user).first()
        other_user = User.objects.exclude(pk=self.review.user_id).first()
        form = self.client.get(self.create_url).context["form"]
        self.assertNotIn("user", form.fields)
        response = self.client.post(
            self.create_url, {**self.data, "game": game.pk, "user": other_user.pk},
        )
        review = Review.objects.published().get(game=game, user=self.review.user)
        self.assertRedirects(response, reverse("ratings:detail", args=[review.pk]))

    def test_unlinked_account_cannot_publish(self):
        """Показать ошибку формы, если учётная запись не связана с автором."""
        User.objects.filter(pk=self.review.user_id).update(account=None)
        count = Review.objects.count()
        response = self.client.post(self.create_url, self.data)
        self.assertContains(response, "Свяжите учётную запись")
        self.assertEqual(Review.objects.count(), count)

    def test_hide_allows_replacement_and_keeps_original_record(self):
        """Скрыть отзыв через POST и разрешить публикацию нового."""
        response = self.client.post(self.create_url, self.data)
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertEqual(self.client.get(self.hide_url).status_code, 405)
        self.assertRedirects(self.client.post(self.hide_url), reverse("ratings:list"))
        self.review.refresh_from_db()
        self.assertEqual(self.review.status, Review.Status.HIDDEN)
        self.assertEqual(self.client.get(self.edit_url).status_code, 404)
        response = self.client.post(self.create_url, {**self.data, "status": "hidden"})
        replacement = Review.objects.published().get(
            game=self.review.game, user=self.review.user,
        )
        self.assertRedirects(response, reverse("ratings:detail", args=[replacement.pk]))

    def test_permissions_and_csrf_protect_writes(self):
        """Запретить изменение без права или CSRF-токена."""
        self.assertEqual(Client().get(self.create_url).status_code, 302)
        restricted = AuthUser.objects.create_user("no-change", is_staff=True)
        self.client.force_login(restricted)
        self.assertEqual(self.client.post(self.hide_url).status_code, 403)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.moderator)
        self.assertEqual(csrf_client.post(self.hide_url).status_code, 403)
        self.assertTrue(Review.objects.published().filter(pk=self.review.pk).exists())

    def test_unknown_filter_shows_bound_form_error(self):
        """Показать ошибку выбора категории при некорректном GET-параметре."""
        response = self.client.get(reverse("ratings:list"), {"category": "²"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("category", response.context["form"].errors)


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
