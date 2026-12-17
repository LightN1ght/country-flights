"""Загрузка текущих данных для выбранных стран."""

from src.api import APIError

COUNTRIES = (
    "Austria",
    "Belgium",
    "Czechia",
    "Denmark",
    "Germany",
    "Italy",
    "Netherlands",
    "Poland",
    "Portugal",
    "Switzerland",
)


def parse_aeroplanes(states: list[object]) -> list[tuple]:
    """Преобразует векторы OpenSky и оставляет только суда в воздухе с координатами."""
    planes = {}
    for state in states:
        if not isinstance(state, list) or len(state) < 10 or not isinstance(state[0], str) or not state[0].strip():
            raise APIError("OpenSky вернул некорректный вектор состояния.")
        if state[8] is not False or state[5] is None or state[6] is None:
            continue
        icao = state[0].strip().lower()
        callsign = state[1].strip() if isinstance(state[1], str) else None
        planes[icao] = (icao, callsign or None, state[2], state[5], state[6], state[7], state[9], state[4])
    return list(planes.values())


def refresh_snapshot(api, database, countries: tuple[str, ...] = COUNTRIES) -> dict[str, int]:
    """Загружает все области и сохраняет новую выборку только после успешных запросов."""
    snapshot = {}
    for country in countries:
        bounds = database.get_bounds(country)
        if bounds is None:
            bounds = api.get_country_bounds(country)
            database.save_bounds(country, bounds)
        snapshot[country] = (bounds, parse_aeroplanes(api.get_aeroplanes(bounds)))
    database.save_snapshot(snapshot)
    return {country: len(data[1]) for country, data in snapshot.items()}
