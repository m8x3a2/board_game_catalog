"""Перенос данных каталога из JSON-файлов в базу данных SQLite.

Запуск из корня проекта: python -m db.import_json
"""

import json

from db.database import BASE_DIR, create_schema, get_connection

DATA_DIR = BASE_DIR / "data"
CATEGORIES_FILE = DATA_DIR / "categories.json"
GAMES_FILE = DATA_DIR / "games.json"
USERS_FILE = DATA_DIR / "users.json"
REVIEWS_FILE = DATA_DIR / "ratings.json"


def load_json(filename):
    """Прочитать список словарей из JSON-файла."""
    with open(filename, encoding="utf-8") as file:
        return json.load(file)


def clear_tables(conn):
    """Удалить старые записи, чтобы импорт можно было запускать повторно.

    Сначала очищаются таблицы, которые ссылаются на другие (reviews, games),
    иначе проверка внешних ключей не даст удалить связанные записи.
    """
    conn.execute("DELETE FROM reviews")
    conn.execute("DELETE FROM games")
    conn.execute("DELETE FROM users")
    conn.execute("DELETE FROM categories")


def import_categories(conn):
    """Перенести категории из categories.json в таблицу categories."""
    categories = load_json(CATEGORIES_FILE)
    conn.executemany(
        """
        INSERT INTO categories (id, name, description)
        VALUES (?, ?, ?)
        """,
        [
            (category["id"], category["name"], category["description"])
            for category in categories
        ],
    )


def import_games(conn):
    """Перенести игры из games.json в таблицу games."""
    games = load_json(GAMES_FILE)
    conn.executemany(
        """
        INSERT INTO games (id, title, category_id, release_year)
        VALUES (?, ?, ?, ?)
        """,
        [
            (
                game["id"],
                game["title"],
                game["category_id"],
                game["release_year"],
            )
            for game in games
        ],
    )


def import_users(conn):
    """Перенести пользователей из users.json в таблицу users."""
    users = load_json(USERS_FILE)
    conn.executemany(
        """
        INSERT INTO users (id, name)
        VALUES (?, ?)
        """,
        [(user["id"], user["name"]) for user in users],
    )


def import_reviews(conn):
    """Перенести отзывы из ratings.json в таблицу reviews."""
    reviews = load_json(REVIEWS_FILE)
    conn.executemany(
        """
        INSERT INTO reviews (id, game_id, user_id, score, comment)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                review["id"],
                review["game_id"],
                review["user_id"],
                int(review["score"]),
                review["comment"],
            )
            for review in reviews
        ],
    )


def import_all(conn):
    """Перенести все данные в порядке зависимостей внешних ключей.

    Категории импортируются раньше игр, игры и пользователи – раньше отзывов:
    иначе запись ссылалась бы на ещё не существующий id.
    """
    clear_tables(conn)
    import_categories(conn)
    import_games(conn)
    import_users(conn)
    import_reviews(conn)


def main():
    """Создать таблицы и выполнить импорт в одной транзакции."""
    conn = get_connection()
    try:
        create_schema(conn)
        import_all(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
