"""View-функции раздела игр: список, карточка игры и подбор игр.

Данные читаются из SQLite (data/board_games.sqlite) SQL-запросами из
sql/queries.sql; значения от пользователя передаются параметрами ?.
"""

from django.shortcuts import render

from db.database import fetch_all, fetch_one
from models.game import rating_label

GAMES_SQL = """
    SELECT
        games.id,
        games.title,
        games.release_year,
        categories.name AS category_name,
        COUNT(reviews.id) AS reviews_count,
        COALESCE(ROUND(AVG(reviews.score), 1), 0) AS average_rating
    FROM games
    JOIN categories
        ON games.category_id = categories.id
    LEFT JOIN reviews
        ON reviews.game_id = games.id
    GROUP BY games.id, games.title, games.release_year, categories.name
    ORDER BY games.title;
"""

GAME_SQL = """
    SELECT
        games.id,
        games.title,
        games.release_year,
        categories.name AS category_name,
        categories.description AS category_description
    FROM games
    JOIN categories
        ON games.category_id = categories.id
    WHERE games.id = ?;
"""

GAME_RATING_SQL = """
    SELECT
        COUNT(id) AS reviews_count,
        COALESCE(ROUND(AVG(score), 1), 0) AS average_rating
    FROM reviews
    WHERE game_id = ?;
"""

GAME_REVIEWS_SQL = """
    SELECT
        reviews.id,
        reviews.score,
        reviews.comment,
        games.id AS game_id,
        games.title AS game_title,
        users.name AS user_name
    FROM reviews
    JOIN games
        ON reviews.game_id = games.id
    JOIN users
        ON reviews.user_id = users.id
    WHERE reviews.game_id = ?
    ORDER BY reviews.id;
"""

CATEGORIES_SQL = """
    SELECT
        id,
        name
    FROM categories
    ORDER BY name;
"""

SEARCH_SQL = """
    SELECT
        games.id,
        games.title,
        games.release_year,
        categories.name AS category_name,
        COUNT(reviews.id) AS reviews_count,
        COALESCE(ROUND(AVG(reviews.score), 1), 0) AS average_rating
    FROM games
    JOIN categories
        ON games.category_id = categories.id
    LEFT JOIN reviews
        ON reviews.game_id = games.id
    WHERE casefold(games.title) LIKE '%' || ? || '%'
        AND (? = 0 OR games.category_id = ?)
        AND games.release_year >= ?
    GROUP BY games.id, games.title, games.release_year, categories.name
    HAVING COALESCE(AVG(reviews.score), 0) >= ?
    ORDER BY average_rating DESC, games.title;
"""


def _int_param(request, name, default=0):
    """Прочитать целое число из GET-параметра или вернуть значение по умолчанию."""
    try:
        return int(request.GET.get(name, default))
    except (TypeError, ValueError):
        return default


def games(request):
    """Страница /games/: список игр с категорией и средней оценкой."""
    context = {
        "games": fetch_all(GAMES_SQL),
    }
    return render(request, "catalog/game_list.html", context)


def game_detail(request, game_id):
    """Страница /games/<id>/: карточка игры с отзывами или код 404."""
    game = fetch_one(GAME_SQL, [game_id])
    context = {
        "game": game,
    }
    if game is not None:
        rating = fetch_one(GAME_RATING_SQL, [game_id])
        context["average"] = rating["average_rating"]
        context["rating_label"] = rating_label(rating["average_rating"])
        context["game_reviews"] = fetch_all(GAME_REVIEWS_SQL, [game_id])
    return render(
        request,
        "catalog/game_detail.html",
        context,
        status=404 if game is None else 200,
    )


def game_search(request):
    """Страница /games/search/: подбор игр по названию, категории, году и оценке."""
    query = request.GET.get("q", "").strip()
    category_id = _int_param(request, "category")
    year_from = _int_param(request, "year_from")
    min_rating = _int_param(request, "min_rating")
    submitted = bool(request.GET)
    found_games = []
    if submitted:
        found_games = fetch_all(
            SEARCH_SQL,
            [query.lower(), category_id, category_id, year_from, min_rating],
        )
    context = {
        "categories": fetch_all(CATEGORIES_SQL),
        "games": found_games,
        "submitted": submitted,
        "query": query,
        "category_id": category_id,
        "year_from": year_from or "",
        "min_rating": min_rating,
        "rating_choices": range(0, 11),
    }
    return render(request, "catalog/game_search.html", context)
