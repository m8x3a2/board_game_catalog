"""Тесты моделей и страниц раздела игр."""

from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth.models import Group, Permission
from django.contrib.auth.models import User as AuthUser
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from members.models import User
from ratings.models import Review

from .context_processors import SITE_NAME
from .models import Category, Game, make_base_slug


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


class GameSlugTests(TestCase):
    """Поле slug, метод save() и get_absolute_url() модели Game."""

    fixtures = ["board_games"]

    def test_base_slug_is_transliterated(self):
        """Русское название переводится в латиницу для адреса страницы."""
        self.assertEqual(make_base_slug("Билет на поезд"), "bilet-na-poezd")
        self.assertEqual(make_base_slug("!!!"), "game")

    def test_new_game_gets_unique_slug(self):
        """Новая игра получает slug с id, одинаковые названия не конфликтуют."""
        first = Game.objects.create(
            title="Каркассон", category_id=1, release_year=2020,
        )
        second = Game.objects.create(
            title="Каркассон", category_id=1, release_year=2021,
        )
        self.assertEqual(first.slug, f"karkasson-{first.pk}")
        self.assertNotEqual(first.slug, second.slug)
        self.assertEqual(first.get_absolute_url(), f"/games/karkasson-{first.pk}/")

    def test_slug_is_kept_after_rename(self):
        """Переименование не меняет адрес уже существующей страницы."""
        game = Game.objects.get(pk=1)
        game.title = "Каркассон: Охотники"
        game.save()
        game.refresh_from_db()
        self.assertEqual(game.slug, "karkasson-1")


class CatalogContextProcessorTests(TestCase):
    """Контекстный процессор catalog_context."""

    fixtures = ["board_games"]

    def test_common_data_in_every_template(self):
        """Название сайта и число игр доступны в шаблонах разных страниц."""
        for url in (reverse("homepage:index"), reverse("ratings:list")):
            response = self.client.get(url)
            self.assertEqual(response.context["site_name"], SITE_NAME)
            self.assertEqual(response.context["games_count"], 8)
            self.assertContains(response, "Игры (8)")


class CatalogAdminTests(TestCase):
    """Административная панель: списки, поиск, inline-формы и права."""

    fixtures = ["board_games"]

    def setUp(self):
        """Войти суперпользователем Django (это не members.User каталога)."""
        admin = AuthUser.objects.create_superuser("admin", "", "test-pass-1")
        self.client.force_login(admin)

    def test_changelists_open(self):
        """Списки всех моделей проекта открываются и содержат данные."""
        for name in (
            "catalog_category", "catalog_game", "members_user", "ratings_review",
        ):
            response = self.client.get(reverse(f"admin:{name}_changelist"))
            self.assertEqual(response.status_code, 200, name)
        response = self.client.get(reverse("admin:catalog_game_changelist"))
        self.assertContains(response, "Каркассон")
        self.assertContains(response, 'href="/games/karkasson-1/"')

    def test_game_search_by_category(self):
        """Поиск игр работает и по полю связанной модели category__name."""
        response = self.client.get(
            reverse("admin:catalog_game_changelist"), {"q": "кооператив"},
        )
        self.assertEqual(response.context["cl"].result_count, 2)

    def test_game_page_has_reviews_inline(self):
        """На странице игры показаны её отзывы и ссылка на сайт."""
        response = self.client.get(reverse("admin:catalog_game_change", args=[1]))
        self.assertContains(response, "Отличная механика")
        self.assertContains(response, "karkasson-1")

    def test_user_page_has_reviews_inline(self):
        """На странице пользователя каталога показаны его отзывы."""
        user = User.objects.get(pk=1)
        response = self.client.get(reverse("admin:members_user_change", args=[1]))
        formset = response.context["inline_admin_formsets"][0].formset
        self.assertEqual(len(formset.forms), user.reviews.count())

    def test_staff_without_delete_permission(self):
        """Сотрудник группы без delete_game не может удалить игру."""
        group = Group.objects.create(name="Модераторы каталога")
        group.permissions.set(Permission.objects.filter(
            codename__in=["view_game", "add_game", "change_game"],
        ))
        staff = AuthUser.objects.create_user("moderator", "", "pass", is_staff=True)
        staff.groups.add(group)
        self.client.force_login(staff)
        changelist = self.client.get(reverse("admin:catalog_game_changelist"))
        self.assertEqual(changelist.status_code, 200)
        delete_url = reverse("admin:catalog_game_delete", args=[8])
        self.assertEqual(self.client.get(delete_url).status_code, 403)


class CatalogTests(TestCase):
    """Проверка страниц /games/, /games/<id>/ и /games/search/."""

    fixtures = ["board_games"]

    def test_named_urls(self):
        """Именованные маршруты пространства имён catalog строят адреса."""
        self.assertEqual(reverse("catalog:list"), "/games/")
        self.assertEqual(
            reverse("catalog:detail", kwargs={"slug": "karkasson-1"}),
            "/games/karkasson-1/",
        )
        self.assertEqual(reverse("catalog:search"), "/games/search/")

    def test_games_list(self):
        """Список игр строится ORM-запросом с аннотациями."""
        response = self.client.get(reverse("catalog:list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/game_list.html")
        self.assertTemplateUsed(response, "catalog/includes/game_card.html")
        self.assertContains(response, "Каркассон")
        self.assertContains(response, 'href="/games/karkasson-1/"')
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
        response = self.client.get(Game.objects.get(pk=1).get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/game_detail.html")
        self.assertContains(response, "Стратегия")
        self.assertContains(response, "8,5/10")
        self.assertContains(response, "Отличная механика")
        self.assertContains(response, "Мария")

    def test_game_without_reviews(self):
        """Игра без отзывов получает оценку 0 и сообщение «Отзывов пока нет»."""
        response = self.client.get("/games/ostrov-dukhov-8/")
        self.assertContains(response, "Остров духов")
        self.assertContains(response, "Пока нет оценок")
        self.assertContains(response, "Отзывов пока нет.")

    def test_missing_game_returns_404(self):
        """Несуществующая игра: get_object_or_404 возвращает код 404."""
        response = self.client.get("/games/net-takoi-igry-999/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "homepage/404.html")
        self.assertEqual(self.client.get("/games/999/").status_code, 404)

    def test_old_id_url_redirects_to_slug(self):
        """Старый адрес /games/<id>/ постоянно перенаправляет на адрес со slug."""
        response = self.client.get("/games/1/")
        self.assertRedirects(response, "/games/karkasson-1/", status_code=301)

    def test_hidden_review_is_not_counted(self):
        """Скрытый отзыв не показывается в карточке и не входит в рейтинг."""
        Review.objects.get(pk=1).hide()
        game = Game.objects.with_rating().get(pk=1)
        self.assertEqual(game.reviews_count, 1)
        response = self.client.get(game.get_absolute_url())
        self.assertNotContains(response, "Отличная механика")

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


class GameFormTests(TestCase):
    """Проверка формы игры и сохранения загруженного изображения."""

    fixtures = ["board_games"]

    def setUp(self):
        """Войти под редактором с правом добавления игр."""
        editor = AuthUser.objects.create_user("game-editor", is_staff=True)
        editor.user_permissions.add(Permission.objects.get(codename="add_game"))
        self.client.force_login(editor)
        self.url = reverse("catalog:create")
        self.data = {"title": "Новая игра", "category": 1, "release_year": 2024}

    def test_upload_and_render_image(self):
        """Проверить файл в хранилище и ссылку на него в карточке."""
        image = BytesIO()
        Image.new("RGB", (10, 10), "orange").save(image, "PNG")
        upload = SimpleUploadedFile(
            "cover.png", image.getvalue(), content_type="image/png",
        )
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            response = self.client.post(self.url, {**self.data, "image": upload})
            game = Game.objects.get(title=self.data["title"])
            self.assertRedirects(response, game.get_absolute_url())
            self.assertEqual(game.image.name, "games/cover.png")
            self.assertTrue(game.image.storage.exists(game.image.name))
            detail = self.client.get(game.get_absolute_url())
            self.assertContains(detail, game.image.url)

    def test_invalid_image_and_future_year_do_not_create_game(self):
        """Отклонить повреждённое изображение и будущий год выпуска."""
        upload = SimpleUploadedFile(
            "broken.png", b"not an image", content_type="image/png",
        )
        response = self.client.post(
            self.url, {**self.data, "image": upload, "release_year": 3000},
        )
        self.assertIn("image", response.context["form"].errors)
        self.assertIn("release_year", response.context["form"].errors)
        self.assertFalse(Game.objects.filter(title=self.data["title"]).exists())


class EmptyCatalogTests(TestCase):
    """Страницы игр на пустой базе (без fixture)."""

    def test_empty_games_list(self):
        """При пустой таблице игр выводится сообщение из {% empty %}."""
        response = self.client.get(reverse("catalog:list"))
        self.assertContains(response, "В каталоге пока нет игр.")
