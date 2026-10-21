"""Вспомогательные средства тестов: временная база данных SQLite."""

import tempfile
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from db import database
from db.import_json import import_all


@contextmanager
def temporary_database(with_data: bool = False):
    """Подменить DB_PATH временной базой: пустой или с данными из JSON."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        path = Path(tmp) / "test.sqlite"
        with patch.object(database, "DB_PATH", path):
            conn = database.get_connection()
            database.create_schema(conn)
            if with_data:
                import_all(conn)
                conn.commit()
            conn.close()
            yield path
