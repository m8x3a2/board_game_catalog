"""Подключение Python к базе данных SQLite каталога настольных игр."""

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "board_games.sqlite"
SCHEMA_FILE = BASE_DIR / "sql" / "schema.sql"


def _casefold(value: str | None) -> str | None:
    """Привести строку к нижнему регистру с учётом кириллицы."""
    return value.lower() if value is not None else None


def get_connection() -> sqlite3.Connection:
    """Открыть соединение с базой и включить проверку внешних ключей.

    Путь к файлу строится от каталога проекта, а не от текущего каталога
    запуска, поэтому Django, pytest и скрипты используют одну и ту же базу.
    Встроенные LOWER() и LIKE в SQLite не меняют регистр кириллицы, поэтому
    для поиска по названию регистрируется функция casefold().
    """
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("casefold", 1, _casefold, deterministic=True)
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Выполнить sql/schema.sql: создать таблицы, если их ещё нет."""
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))


def fetch_all(query: str, params: list | tuple = ()) -> list[sqlite3.Row]:
    """Выполнить SELECT и вернуть все строки с доступом к полям по имени."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(query, params).fetchall()
    finally:
        conn.close()


def fetch_one(query: str, params: list | tuple = ()) -> sqlite3.Row | None:
    """Выполнить SELECT и вернуть первую строку или None."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(query, params).fetchone()
    finally:
        conn.close()
