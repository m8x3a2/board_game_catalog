"""Инспекция исходной базы ПР7 перед переносом данных в Django ORM.

Скрипт только читает data/board_games.sqlite: выводит таблицы, столбцы,
количество записей и проверяет, что внешние ключи ссылаются на
существующие записи. Запуск из корня проекта:
python db/inspect_source_db.py
"""

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB = BASE_DIR / "data" / "board_games.sqlite"

# Внешние ключи исходной базы: (таблица, столбец, таблица-родитель).
FOREIGN_KEYS = [
    ("games", "category_id", "categories"),
    ("reviews", "game_id", "games"),
    ("reviews", "user_id", "users"),
]


def main():
    """Вывести структуру исходной базы и результаты проверок."""
    if not SOURCE_DB.exists():
        raise FileNotFoundError(f"Исходная база не найдена: {SOURCE_DB}")

    with sqlite3.connect(SOURCE_DB) as connection:
        connection.row_factory = sqlite3.Row
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """,
        ).fetchall()

        for (table_name,) in tables:
            print(f"\nТаблица: {table_name}")
            columns = connection.execute(
                f'PRAGMA table_info("{table_name}")',
            ).fetchall()
            for column in columns:
                print(
                    f"  {column['name']}: {column['type']}, "
                    f"NOT NULL={column['notnull']}, PK={column['pk']}",
                )
            count = connection.execute(
                f'SELECT COUNT(*) FROM "{table_name}"',
            ).fetchone()[0]
            print(f"  записей: {count}")

        print("\nПроверка ссылок внешних ключей:")
        for table, column, parent in FOREIGN_KEYS:
            broken = connection.execute(
                f"""
                SELECT COUNT(*)
                FROM "{table}"
                WHERE "{column}" NOT IN (SELECT id FROM "{parent}")
                """,
            ).fetchone()[0]
            print(f"  {table}.{column} -> {parent}.id: без пары {broken}")

        scores = connection.execute(
            "SELECT MIN(score), MAX(score) FROM reviews",
        ).fetchone()
        print(f"\nОценки отзывов: от {scores[0]} до {scores[1]}")


if __name__ == "__main__":
    main()
