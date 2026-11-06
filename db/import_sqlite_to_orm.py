"""Перенос данных из базы ПР7 в таблицы, управляемые Django ORM.

Источник – data/board_games.sqlite (не изменяется), приёмник – база Django
db.sqlite3 с применёнными миграциями. Идентификаторы записей сохраняются,
поэтому связи между играми, категориями, пользователями и отзывами
переносятся без изменений. Запуск из корня проекта:
python db/import_sqlite_to_orm.py
"""

import os
import sqlite3
import sys
from pathlib import Path

import django
from django.db import transaction

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

SOURCE_DB = BASE_DIR / "data" / "board_games.sqlite"

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "boardgames.settings")
django.setup()

# Модели импортируются только после инициализации Django.
from catalog.models import Category, Game  # noqa: E402
from members.models import User  # noqa: E402
from ratings.models import Review  # noqa: E402


def read_source():
    """Прочитать все таблицы исходной базы в порядке зависимостей."""
    with sqlite3.connect(SOURCE_DB) as connection:
        connection.row_factory = sqlite3.Row
        return {
            "categories": connection.execute(
                "SELECT id, name, description FROM categories ORDER BY id",
            ).fetchall(),
            "games": connection.execute(
                "SELECT id, title, category_id, release_year "
                "FROM games ORDER BY id",
            ).fetchall(),
            "users": connection.execute(
                "SELECT id, name FROM users ORDER BY id",
            ).fetchall(),
            "reviews": connection.execute(
                "SELECT id, game_id, user_id, score, comment "
                "FROM reviews ORDER BY id",
            ).fetchall(),
        }


def main():
    """Перенести записи в порядке зависимостей одной транзакцией."""
    if not SOURCE_DB.exists():
        raise FileNotFoundError(f"Исходная база не найдена: {SOURCE_DB}")

    source = read_source()

    # Одна транзакция: при ошибке не сохранится частично перенесённый набор.
    with transaction.atomic():
        # Сначала независимые сущности, затем ссылающиеся на них.
        for row in source["categories"]:
            Category.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "name": row["name"],
                    "description": row["description"] or "",
                },
            )
        for row in source["games"]:
            Game.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "title": row["title"],
                    "category_id": row["category_id"],
                    "release_year": row["release_year"],
                },
            )
        for row in source["users"]:
            User.objects.update_or_create(
                pk=row["id"],
                defaults={"name": row["name"]},
            )
        for row in source["reviews"]:
            Review.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "game_id": row["game_id"],
                    "user_id": row["user_id"],
                    "score": row["score"],
                    "comment": row["comment"] or "",
                },
            )

    print("Перенос данных завершён.")
    print(f"Категорий: {Category.objects.count()}")
    print(f"Игр: {Game.objects.count()}")
    print(f"Пользователей: {User.objects.count()}")
    print(f"Отзывов: {Review.objects.count()}")


if __name__ == "__main__":
    main()
