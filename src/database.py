"""Создание таблиц и атомарное сохранение текущей выборки."""

import psycopg2
from psycopg2.extras import execute_values


class Database:
    """Хранит параметры подключения и загружает результаты в PostgreSQL."""

    def __init__(self, config: dict[str, str]) -> None:
        """Принимает параметры подключения psycopg2."""
        self.config = config

    def create_tables(self) -> None:
        """Создаёт таблицы стран, самолётов и их областей поиска."""
        with psycopg2.connect(**self.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS countries (
                        id SERIAL PRIMARY KEY, name TEXT UNIQUE NOT NULL,
                        lamin DOUBLE PRECISION NOT NULL, lamax DOUBLE PRECISION NOT NULL,
                        lomin DOUBLE PRECISION NOT NULL, lomax DOUBLE PRECISION NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS aeroplanes (
                        icao24 TEXT PRIMARY KEY, callsign TEXT, origin_country TEXT,
                        longitude DOUBLE PRECISION, latitude DOUBLE PRECISION,
                        baro_altitude DOUBLE PRECISION, velocity DOUBLE PRECISION,
                        last_contact BIGINT
                    );
                    CREATE TABLE IF NOT EXISTS country_aeroplanes (
                        country_id INTEGER REFERENCES countries(id) ON DELETE CASCADE,
                        icao24 TEXT REFERENCES aeroplanes(icao24) ON DELETE CASCADE,
                        PRIMARY KEY (country_id, icao24)
                    );
                """)

    def get_bounds(self, name: str) -> dict[str, float] | None:
        """Возвращает сохранённые координаты страны, если они уже известны."""
        with psycopg2.connect(**self.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT lamin, lamax, lomin, lomax FROM countries WHERE name = %s", (name,))
                row = cursor.fetchone()
        return dict(zip(("lamin", "lamax", "lomin", "lomax"), row)) if row else None

    def save_bounds(self, name: str, bounds: dict[str, float]) -> None:
        """Сохраняет найденные границы для повторного использования."""
        with psycopg2.connect(**self.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO countries (name, lamin, lamax, lomin, lomax)
                    VALUES (%s, %s, %s, %s, %s) ON CONFLICT (name) DO NOTHING
                """,
                    (name, bounds["lamin"], bounds["lamax"], bounds["lomin"], bounds["lomax"]),
                )

    def save_snapshot(self, snapshot: dict[str, tuple[dict[str, float], list[tuple]]]) -> None:
        """Заменяет выборку целиком в одной транзакции после успешных запросов."""
        with psycopg2.connect(**self.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM country_aeroplanes")
                cursor.execute("DELETE FROM aeroplanes")
                for name, (bounds, planes) in snapshot.items():
                    cursor.execute(
                        """
                        INSERT INTO countries (name, lamin, lamax, lomin, lomax)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (name) DO UPDATE SET lamin = EXCLUDED.lamin, lamax = EXCLUDED.lamax,
                            lomin = EXCLUDED.lomin, lomax = EXCLUDED.lomax RETURNING id
                    """,
                        (name, bounds["lamin"], bounds["lamax"], bounds["lomin"], bounds["lomax"]),
                    )
                    country_id = cursor.fetchone()[0]
                    if not planes:
                        continue
                    execute_values(
                        cursor,
                        """
                        INSERT INTO aeroplanes
                        (icao24, callsign, origin_country, longitude, latitude, baro_altitude, velocity, last_contact)
                        VALUES %s ON CONFLICT (icao24) DO UPDATE SET
                        callsign = EXCLUDED.callsign, origin_country = EXCLUDED.origin_country,
                        longitude = EXCLUDED.longitude, latitude = EXCLUDED.latitude,
                        baro_altitude = EXCLUDED.baro_altitude, velocity = EXCLUDED.velocity,
                        last_contact = EXCLUDED.last_contact
                        WHERE EXCLUDED.last_contact >= aeroplanes.last_contact
                            OR aeroplanes.last_contact IS NULL
                    """,
                        planes,
                    )
                    execute_values(
                        cursor,
                        """
                        INSERT INTO country_aeroplanes (country_id, icao24) VALUES %s ON CONFLICT DO NOTHING
                    """,
                        [(country_id, plane[0]) for plane in planes],
                    )
