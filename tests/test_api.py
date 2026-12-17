from unittest.mock import Mock, patch

import pytest
import requests

from src.api import APIError, OpenSkyAircraftAPI


def test_bounds_are_cached_and_validated():
    api = OpenSkyAircraftAPI()
    with patch.object(api, "_request_json", return_value=[{"boundingbox": ["45", "48", "5", "11"]}]) as request:
        assert api.get_country_bounds("Switzerland") == {"lamin": 45, "lamax": 48, "lomin": 5, "lomax": 11}
        api.get_country_bounds("switzerland")
        assert request.call_count == 1


def test_invalid_bounds():
    api = OpenSkyAircraftAPI()
    with patch.object(api, "_request_json", return_value=[{"boundingbox": ["91", "92", "5", "11"]}]):
        with pytest.raises(APIError):
            api.get_country_bounds("Bad")


def test_aircraft_empty_and_invalid_response():
    api = OpenSkyAircraftAPI()
    with patch.object(api, "_request_json", return_value={"states": None}):
        assert api.get_aeroplanes({}) == []
    with patch.object(api, "_request_json", return_value={}):
        with pytest.raises(APIError):
            api.get_aeroplanes({})


def test_http_error_and_partial_credentials():
    with pytest.raises(APIError):
        OpenSkyAircraftAPI(client_id="id")
    with patch("src.api.requests.request", side_effect=requests.Timeout):
        with pytest.raises(APIError, match="вовремя"):
            OpenSkyAircraftAPI._request_json("OpenSky", "GET", "https://example.com")


def test_oauth_token_is_used():
    api = OpenSkyAircraftAPI(client_id="id", client_secret="secret")
    with patch.object(api, "_request_json", side_effect=[{"access_token": "token"}, {"states": [[1]]}]) as request:
        assert api.get_aeroplanes({"lamin": 1}) == [[1]]
        assert request.call_args.kwargs["headers"] == {"Authorization": "Bearer token"}
