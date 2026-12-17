"""Консольная программа для загрузки и анализа самолётов."""

import os

import psycopg2
from dotenv import load_dotenv

from src.api import APIError, OpenSkyAircraftAPI
from src.database import Database
from src.db_manager import DBManager
from src.service import refresh_snapshot


def main() -> None:
    """Подключается к БД и запускает меню загрузки и запросов."""
    load_dotenv()
    config = {
        "dbname": os.getenv("DB_NAME", "country_flights"),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", ""),
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
    }
    database = Database(config)
    manager = DBManager(config)
    try:
        database.create_tables()
        api = OpenSkyAircraftAPI(
            nominatim_url=os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search"),
            client_id=os.getenv("OPENSKY_CLIENT_ID"),
            client_secret=os.getenv("OPENSKY_CLIENT_SECRET"),
        )
    except (psycopg2.Error, APIError) as error:
        print(f"Не удалось запустить программу: {error}")
        return
    while True:
        print("\n1 — обновить данные; 2 — страны и количество; 3 — все самолёты; 4 — средняя скорость")
        print("5 — скорость выше средней; 6 — поиск по позывному; 0 — выход")
        choice = input("Выберите действие: ").strip()
        if choice == "0":
            return
        try:
            if choice == "1":
                result = refresh_snapshot(api, database)
            elif choice == "2":
                result = manager.get_countries_and_aeroplanes_count()
            elif choice == "3":
                result = manager.get_all_aeroplanes()
            elif choice == "4":
                result = manager.get_avg_speed()
            elif choice == "5":
                result = manager.get_aeroplanes_with_higher_speed()
            elif choice == "6":
                keyword = input("Введите часть позывного: ").strip()
                if not keyword:
                    print("Введите непустую строку.")
                    continue
                result = manager.get_aeroplanes_with_keyword(keyword)
            else:
                print("Неизвестный пункт меню.")
                continue
            print(result if result is not None else "Нет данных о скорости.")
        except (psycopg2.Error, APIError) as error:
            print(f"Ошибка: {error}")


if __name__ == "__main__":
    main()
