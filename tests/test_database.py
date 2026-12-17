import os
import uuid

import psycopg2
import pytest
from psycopg2 import sql

from src.database import Database
from src.db_manager import DBManager


@pytest.fixture
def database():
    """Использует отдельную временную схему в тестовой базе PostgreSQL."""
    dsn = os.getenv("TEST_DATABASE_DSN")
    if not dsn:
        pytest.skip("Укажите TEST_DATABASE_DSN для интеграционных тестов PostgreSQL")
    schema = "test_" + uuid.uuid4().hex
    with psycopg2.connect(dsn) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql.SQL("CREATE SCHEMA {} ").format(sql.Identifier(schema)))
    config = {"dsn": dsn, "options": f"-c search_path={schema}"}
    db = Database(config)
    db.create_tables()
    yield db, DBManager(config)
    with psycopg2.connect(dsn) as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_queries_and_overlapping_areas(database):
    db, manager = database
    bounds = {"lamin": 1, "lamax": 2, "lomin": 3, "lomax": 4}
    plane1 = ("abc123", "ACA123", "Canada", 3.5, 1.5, 1000, 100, 10)
    plane2 = ("def456", "TST%", "France", 3.6, 1.6, 2000, 200, 11)
    plane3 = ("aaa111", None, "France", 3.6, 1.6, None, None, 11)
    db.save_snapshot({"A": (bounds, [plane1, plane2, plane3]), "B": (bounds, [plane1]), "C": (bounds, [])})
    assert db.get_bounds("A") == bounds
    assert manager.get_countries_and_aeroplanes_count() == [("A", 3), ("B", 1), ("C", 0)]
    assert len(manager.get_all_aeroplanes()) == 3
    assert manager.get_avg_speed() == 150
    assert [row[0] for row in manager.get_aeroplanes_with_higher_speed()] == ["def456"]
    assert [row[0] for row in manager.get_aeroplanes_with_keyword("aca")] == ["abc123"]
    assert [row[0] for row in manager.get_aeroplanes_with_keyword("%")] == ["def456"]
    db.save_snapshot({"A": (bounds, [])})
    assert manager.get_all_aeroplanes() == []
    assert manager.get_avg_speed() is None
    assert manager.get_countries_and_aeroplanes_count() == [("A", 0), ("B", 0), ("C", 0)]


def test_failed_snapshot_is_rolled_back(database):
    db, manager = database
    bounds = {"lamin": 1, "lamax": 2, "lomin": 3, "lomax": 4}
    plane = ("abc123", "ACA", "Canada", 3.5, 1.5, 1000, 100, 10)
    db.save_snapshot({"A": (bounds, [plane])})
    with pytest.raises(psycopg2.Error):
        db.save_snapshot({"A": (bounds, [(None, "X", "X", 0, 0, 0, 0, 0)])})
    assert manager.get_all_aeroplanes()[0][0] == "abc123"
