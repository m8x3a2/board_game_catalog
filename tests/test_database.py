"""Тесты слоя базы данных SQLite: схема, импорт JSON и SQL-запросы."""

import json
import re
import sqlite3

import pytest

from db import database
from db.import_json import main as import_main
from db.testing import temporary_database

TABLE_FILES = {
    "categories": "categories.json",
    "games": "games.json",
    "users": "users.json",
    "reviews": "ratings.json",
}


def _queries() -> list[tuple[str, str]]:
    """Разобрать sql/queries.sql на пары (заголовок, текст запроса)."""
    text = (database.BASE_DIR / "sql" / "queries.sql").read_text(encoding="utf-8")
    result = []
    for block in re.split(r"\n(?=-- Запрос \d+)", text)[1:]:
        lines = block.splitlines()
        sql_lines = [line for line in lines if not line.startswith("--")]
        result.append((lines[0], "\n".join(sql_lines).split(";")[0]))
    return result


def test_schema_creates_tables_and_foreign_keys() -> None:
    """Схема создаёт четыре таблицы, повторный запуск не вызывает ошибку."""
    with temporary_database():
        conn = database.get_connection()
        database.create_schema(conn)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'",
        ).fetchall()
        foreign_keys = conn.execute("PRAGMA foreign_key_list(reviews)").fetchall()
        conn.close()
    assert {row[0] for row in tables} == set(TABLE_FILES)
    assert {row[2] for row in foreign_keys} == {"games", "users"}


def test_import_matches_json_files() -> None:
    """Количество записей в таблицах совпадает с JSON-файлами."""
    with temporary_database():
        import_main()
        import_main()  # повторный импорт не создаёт дубликатов
        counts = {
            table: database.fetch_one(
                "SELECT COUNT(*) AS total FROM " + table,
            )["total"]
            for table in TABLE_FILES
        }
    data_dir = database.BASE_DIR / "data"
    for table, filename in TABLE_FILES.items():
        items = json.loads((data_dir / filename).read_text(encoding="utf-8"))
        assert counts[table] == len(items)


def test_foreign_keys_are_checked() -> None:
    """PRAGMA foreign_keys = ON не даёт сослаться на несуществующую игру."""
    with temporary_database(with_data=True):
        conn = database.get_connection()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO reviews (game_id, user_id, score) VALUES (?, ?, ?)",
                (999, 1, 5),
            )
        conn.close()


def test_all_queries_from_file_run() -> None:
    """Каждый запрос из sql/queries.sql выполняется на данных проекта."""
    queries = _queries()
    assert len(queries) >= 10
    with temporary_database(with_data=True):
        for title, sql in queries:
            assert database.fetch_all(sql) is not None, title


def test_fetch_all_returns_named_rows() -> None:
    """fetch_all() возвращает sqlite3.Row с доступом к полям по имени."""
    with temporary_database(with_data=True):
        rows = database.fetch_all(
            "SELECT title FROM games WHERE release_year >= ? ORDER BY title",
            [2017],
        )
    assert [row["title"] for row in rows] == ["Азул", "Остров духов"]
