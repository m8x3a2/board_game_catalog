"""Главная страница и обработчик ошибки 404."""

from django.db.models import Count
from django.shortcuts import render
from django.views.generic import TemplateView

from boardgames.utils import DataMixin
from catalog.models import Category, Game
from members.models import User
from ratings.models import Review


class HomeView(DataMixin, TemplateView):
    """Главная страница: описание каталога, счётчики из базы и разделы."""

    template_name = "homepage/index.html"
    title_page = "Главная"

    def get_context_data(self, **kwargs):
        """Передать счётчики каталога и число игр по категориям."""
        context = super().get_context_data(**kwargs)
        context["summary"] = {
            "games_count": Game.objects.count(),
            "categories_count": Category.objects.count(),
            "users_count": User.objects.count(),
            "reviews_count": Review.objects.published().count(),
        }
        # Категории без игр тоже выводятся: для них games_count = 0.
        context["categories"] = Category.objects.annotate(
            games_count=Count("games"),
        ).order_by("-games_count", "name")
        return context


def page_not_found(request, exception):
    """Собственная страница ошибки 404 для любого неизвестного адреса."""
    return render(request, "homepage/404.html", status=404)
