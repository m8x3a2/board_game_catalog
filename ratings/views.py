"""View-функции раздела отзывов: список, отдельный отзыв и статистика.

Данные читаются из SQLite (data/board_games.sqlite) SQL-запросами из
sql/queries.sql; значения от пользователя передаются параметрами ?.
"""

from django.shortcuts import render

from db.database import fetch_all, fetch_one

REVIEWS_SQL = """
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
    ORDER BY reviews.id;
"""

REVIEW_SQL = """
    SELECT
        reviews.id,
        reviews.score,
        reviews.comment,
        games.id AS game_id,
        games.title AS game_title,
        categories.name AS category_name,
        users.name AS user_name
    FROM reviews
    JOIN games
        ON reviews.game_id = games.id
    JOIN categories
        ON games.category_id = categories.id
    JOIN users
        ON reviews.user_id = users.id
    WHERE reviews.id = ?;
"""

SUMMARY_SQL = """
    SELECT
        (SELECT COUNT(*) FROM games) AS games_count,
        (SELECT COUNT(*) FROM categories) AS categories_count,
        (SELECT COUNT(*) FROM users) AS users_count,
        COUNT(*) AS reviews_count,
        ROUND(AVG(score), 1) AS average_score,
        MIN(score) AS min_score,
        MAX(score) AS max_score
    FROM reviews;
"""

CATEGORY_STATS_SQL = """
    SELECT
        categories.name,
        COUNT(DISTINCT games.id) AS games_count,
        COUNT(reviews.id) AS reviews_count,
        ROUND(AVG(reviews.score), 1) AS average_score
    FROM categories
    LEFT JOIN games
        ON games.category_id = categories.id
    LEFT JOIN reviews
        ON reviews.game_id = games.id
    GROUP BY categories.id, categories.name
    ORDER BY games_count DESC, categories.name;
"""

USER_STATS_SQL = """
    SELECT
        users.name AS user_name,
        COUNT(reviews.id) AS reviews_count,
        COALESCE(ROUND(AVG(reviews.score), 1), 0) AS average_score
    FROM users
    LEFT JOIN reviews
        ON reviews.user_id = users.id
    GROUP BY users.id, users.name
    ORDER BY reviews_count DESC, users.name;
"""

POPULAR_GAMES_SQL = """
    SELECT
        games.id,
        games.title,
        COUNT(reviews.id) AS reviews_count,
        ROUND(AVG(reviews.score), 1) AS average_rating
    FROM games
    JOIN reviews
        ON reviews.game_id = games.id
    GROUP BY games.id, games.title
    HAVING COUNT(reviews.id) >= ?
        AND AVG(reviews.score) >= ?
    ORDER BY average_rating DESC, games.title;
"""

TOP_GAMES_SQL = """
    SELECT
        games.id,
        games.title,
        ROUND(AVG(reviews.score), 1) AS average_rating
    FROM games
    JOIN reviews
        ON reviews.game_id = games.id
    GROUP BY games.id, games.title
    ORDER BY average_rating DESC, games.title
    LIMIT 3;
"""

UNREVIEWED_GAMES_SQL = """
    SELECT
        games.id,
        games.title
    FROM games
    WHERE games.id NOT IN (
        SELECT reviews.game_id
        FROM reviews
    )
    ORDER BY games.title;
"""

POPULAR_MIN_REVIEWS = 2
POPULAR_MIN_RATING = 8


def reviews(request):
    """Страница /reviews/: все отзывы с названием игры и именем автора."""
    context = {
        "reviews": fetch_all(REVIEWS_SQL),
    }
    return render(request, "ratings/review_list.html", context)


def review_detail(request, review_id):
    """Страница /reviews/<id>/: отзыв со связанными игрой и пользователем."""
    review = fetch_one(REVIEW_SQL, [review_id])
    context = {
        "review": review,
    }
    return render(
        request,
        "ratings/review_detail.html",
        context,
        status=404 if review is None else 200,
    )


def statistics(request):
    """Страница /reviews/statistics/: агрегаты и группировки по каталогу."""
    context = {
        "summary": fetch_one(SUMMARY_SQL),
        "category_stats": fetch_all(CATEGORY_STATS_SQL),
        "user_stats": fetch_all(USER_STATS_SQL),
        "popular_games": fetch_all(
            POPULAR_GAMES_SQL,
            [POPULAR_MIN_REVIEWS, POPULAR_MIN_RATING],
        ),
        "popular_min_reviews": POPULAR_MIN_REVIEWS,
        "popular_min_rating": POPULAR_MIN_RATING,
        "top_games": fetch_all(TOP_GAMES_SQL),
        "unreviewed_games": fetch_all(UNREVIEWED_GAMES_SQL),
    }
    return render(request, "ratings/statistics.html", context)
