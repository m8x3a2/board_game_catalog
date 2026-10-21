"""View-функции главной страницы и собственной страницы ошибки 404."""

from django.shortcuts import render

from db.database import fetch_all, fetch_one

SUMMARY_SQL = """
    SELECT
        (SELECT COUNT(*) FROM games) AS games_count,
        (SELECT COUNT(*) FROM categories) AS categories_count,
        (SELECT COUNT(*) FROM users) AS users_count,
        (SELECT COUNT(*) FROM reviews) AS reviews_count;
"""

CATEGORIES_SQL = """
    SELECT
        categories.id,
        categories.name,
        categories.description,
        COUNT(games.id) AS games_count
    FROM categories
    LEFT JOIN games
        ON games.category_id = categories.id
    GROUP BY categories.id, categories.name, categories.description
    ORDER BY games_count DESC, categories.name;
"""


def index(request):
    """Главная страница: описание каталога, счётчики из SQLite и разделы."""
    context = {
        "summary": fetch_one(SUMMARY_SQL),
        "categories": fetch_all(CATEGORIES_SQL),
    }
    return render(request, "homepage/index.html", context)


def page_not_found(request, exception):
    """Собственная страница ошибки 404 для любого неизвестного адреса."""
    return render(request, "homepage/404.html", status=404)
