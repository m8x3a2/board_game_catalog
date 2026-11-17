"""View-функции главной страницы и собственной страницы ошибки 404."""

from django.db.models import Count
from django.shortcuts import render

from catalog.models import Category, Game
from members.models import User
from ratings.models import Review


def index(request):
    """Главная страница: описание каталога, счётчики из базы и разделы."""
    context = {
        "summary": {
            "games_count": Game.objects.count(),
            "categories_count": Category.objects.count(),
            "users_count": User.objects.count(),
            "reviews_count": Review.objects.published().count(),
        },
        # Категории без игр тоже выводятся: для них games_count = 0.
        "categories": Category.objects.annotate(
            games_count=Count("games"),
        ).order_by("-games_count", "name"),
    }
    return render(request, "homepage/index.html", context)


def page_not_found(request, exception):
    """Собственная страница ошибки 404 для любого неизвестного адреса."""
    return render(request, "homepage/404.html", status=404)
