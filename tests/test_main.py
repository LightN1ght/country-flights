from unittest.mock import Mock, patch

from main import main


def test_menu_uses_database_queries_and_checks_empty_keyword(capsys):
    manager = Mock()
    manager.get_avg_speed.return_value = None
    with (
        patch("main.Database"),
        patch("main.DBManager", return_value=manager),
        patch("main.OpenSkyAircraftAPI"),
        patch("builtins.input", side_effect=["4", "6", "", "6", "ACA", "0"]),
    ):
        main()
    manager.get_aeroplanes_with_keyword.assert_called_once_with("ACA")
    assert "Нет данных о скорости" in capsys.readouterr().out
