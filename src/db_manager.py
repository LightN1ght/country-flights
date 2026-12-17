"""Запросы к сохранённой выборке самолётов."""

import psycopg2


class DBManager:
    """Предоставляет методы анализа стран и самолётов в PostgreSQL."""

    def __init__(self, config: dict[str, str]) -> None:
        """Принимает параметры подключения psycopg2."""
        self.config = config

    def _fetch(self, query: str, params: tuple = ()) -> list[tuple]:
        """Выполняет запрос и возвращает его строки."""
        with psycopg2.connect(**self.config) as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """Возвращает все страны и число самолётов в каждой области."""
        return self._fetch("""
            SELECT c.name, COUNT(ca.icao24) FROM countries c
            LEFT JOIN country_aeroplanes ca ON ca.country_id = c.id
            GROUP BY c.id ORDER BY c.name
        """)

    def get_all_aeroplanes(self) -> list[tuple]:
        """Возвращает самолёты и их сохранённые характеристики."""
        return self._fetch("SELECT * FROM aeroplanes ORDER BY icao24")

    def get_avg_speed(self) -> float | None:
        """Возвращает среднюю известную скорость в м/с или None."""
        return self._fetch("SELECT AVG(velocity) FROM aeroplanes")[0][0]

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Возвращает самолёты со скоростью выше средней."""
        return self._fetch(
            "SELECT * FROM aeroplanes WHERE velocity > (SELECT AVG(velocity) FROM aeroplanes) ORDER BY icao24"
        )

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """Ищет буквальную подстроку в позывном без учёта регистра."""
        return self._fetch(
            "SELECT * FROM aeroplanes WHERE strpos(lower(callsign), lower(%s)) > 0 ORDER BY icao24", (keyword,)
        )
