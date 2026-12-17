from unittest.mock import Mock

import pytest

from src.api import APIError
from src.service import parse_aeroplanes, refresh_snapshot


def test_parse_only_airborne_with_coordinates_and_deduplicate():
    flying = ["abc123", " ACA123 ", "Canada", 1, 2, 10.0, 20.0, 3000, False, 120.0]
    ground = ["def456", "GROUND", "Canada", 1, 2, 10.0, 20.0, 0, True, 0]
    unknown = ["aaa111", None, "Canada", 1, 2, None, 20, 0, False, None]
    assert parse_aeroplanes([flying, flying, ground, unknown]) == [
        ("abc123", "ACA123", "Canada", 10.0, 20.0, 3000, 120.0, 2)
    ]
    with pytest.raises(APIError):
        parse_aeroplanes([["bad"]])


def test_refresh_uses_cached_bounds_and_preserves_old_snapshot_on_error():
    api = Mock()
    db = Mock()
    bounds = {"lamin": 1, "lamax": 2, "lomin": 3, "lomax": 4}
    db.get_bounds.side_effect = [bounds, None]
    api.get_country_bounds.return_value = bounds
    api.get_aeroplanes.side_effect = [[], APIError("ошибка")]
    with pytest.raises(APIError):
        refresh_snapshot(api, db, ("A", "B"))
    api.get_country_bounds.assert_called_once_with("B")
    db.save_bounds.assert_called_once_with("B", bounds)
    db.save_snapshot.assert_not_called()


def test_refresh_saves_complete_snapshot():
    api = Mock()
    db = Mock()
    db.get_bounds.return_value = {"lamin": 1}
    api.get_aeroplanes.return_value = []
    assert refresh_snapshot(api, db, ("A", "B")) == {"A": 0, "B": 0}
    db.save_snapshot.assert_called_once()
