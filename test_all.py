"""Tests for message parser, PKP API client, response formatting, and webhook."""

import pytest
from unittest.mock import MagicMock
from datetime import date
from fastapi.testclient import TestClient
from requests import HTTPError

from message_parser import parse_train_query
from pkp_api import PKPApi, format_delay_response
from mock_data import MOCK_STATIONS, MOCK_ROUTES, MOCK_SCHEDULES, MOCK_OPERATIONS


# --- Message Parser Tests ---

class TestParseTrainQuery:
    def test_category_and_number(self):
        assert parse_train_query("EIC 1400") == {"category": "EIC", "number": "1400"}

    def test_category_and_number_no_space(self):
        assert parse_train_query("IC5300") == {"category": "IC", "number": "5300"}

    def test_lowercase(self):
        assert parse_train_query("eic 1400") == {"category": "EIC", "number": "1400"}

    def test_number_only(self):
        assert parse_train_query("1400") == {"category": None, "number": "1400"}

    def test_all_categories(self):
        for cat in ["EIC", "EIP", "IC", "TLK", "KM", "KS", "KD", "KW", "REG", "R", "S", "PN"]:
            result = parse_train_query(f"{cat} 1234")
            assert result == {"category": cat, "number": "1234"}

    def test_unknown_category(self):
        assert parse_train_query("XYZ 1400") is None

    def test_garbage(self):
        assert parse_train_query("hello world") is None

    def test_empty(self):
        assert parse_train_query("") is None

    def test_whitespace(self):
        assert parse_train_query("  EIC  1400  ") == {"category": "EIC", "number": "1400"}

    def test_short_number(self):
        assert parse_train_query("IC 12") is None  # too short

    def test_five_digit_number(self):
        assert parse_train_query("TLK 51001") == {"category": "TLK", "number": "51001"}


# --- Mock PKP API ---

class MockPKPApi(PKPApi):
    """PKP API client that returns mock data instead of making HTTP requests."""

    def __init__(self):
        self.session = MagicMock()
        self._train_lookup = {}

    def _get(self, path: str) -> dict:
        # Route schedules by path
        if "/schedules/routes/" in path:
            return {"routes": MOCK_ROUTES}
        for (sid, oid), sched in MOCK_SCHEDULES.items():
            if path == f"/schedules/route/{sid}/{oid}":
                return sched
        for (sid, oid), ops in MOCK_OPERATIONS.items():
            if f"/operations/train/{sid}/{oid}/" in path:
                return ops
        resp = MagicMock()
        resp.status_code = 404
        raise HTTPError(response=resp)

    def get_stations_dict(self) -> dict:
        return MOCK_STATIONS

    def _save_train_lookup(self):
        pass  # Don't write to disk in tests


# --- Find Train Tests ---

class TestFindTrain:
    def setup_method(self):
        self.api = MockPKPApi()

    def test_find_eic_1400(self):
        result = self.api.find_train("EIC", "1400", date(2026, 3, 5))
        assert result is not None
        assert result["schedule"]["nationalNumber"] == "1400"
        assert result["schedule"]["commercialCategorySymbol"] == "EIC"
        assert result["operations"] is not None

    def test_find_ic_5300(self):
        result = self.api.find_train("IC", "5300", date(2026, 3, 5))
        assert result is not None
        assert result["schedule"]["nationalNumber"] == "5300"

    def test_find_by_number_only(self):
        result = self.api.find_train(None, "1400", date(2026, 3, 5))
        assert result is not None
        assert result["schedule"]["nationalNumber"] == "1400"

    def test_wrong_category(self):
        result = self.api.find_train("TLK", "1400", date(2026, 3, 5))
        assert result is None  # 1400 is EIC, not TLK

    def test_nonexistent_train(self):
        result = self.api.find_train("IC", "9999", date(2026, 3, 5))
        assert result is None

    def test_train_without_operations(self):
        result = self.api.find_train("TLK", "5100", date(2026, 3, 5))
        assert result is not None
        assert result["operations"] is None


# --- Format Response Tests ---

class TestFormatDelayResponse:
    def test_train_not_found(self):
        result = format_delay_response(None, MOCK_STATIONS)
        assert "Nie znaleziono" in result

    def test_delayed_train(self):
        api = MockPKPApi()
        train = api.find_train("EIC", "1400", date(2026, 3, 5))
        result = format_delay_response(train, MOCK_STATIONS)
        assert "EIC 1400" in result
        assert "Opoznienie: 10 min" in result
        assert "Gdansk Glowny" in result
        assert "Krakow Glowny" in result

    def test_punctual_train(self):
        api = MockPKPApi()
        train = api.find_train("IC", "5300", date(2026, 3, 5))
        result = format_delay_response(train, MOCK_STATIONS)
        assert "IC 5300" in result
        assert "Punktualnie!" in result

    def test_early_train(self):
        api = MockPKPApi()
        train = api.find_train("EIP", "3500", date(2026, 3, 5))
        result = format_delay_response(train, MOCK_STATIONS)
        assert "EIP 3500" in result
        assert "Przed czasem: 2 min" in result

    def test_no_operations(self):
        api = MockPKPApi()
        train = api.find_train("TLK", "5100", date(2026, 3, 5))
        result = format_delay_response(train, MOCK_STATIONS)
        assert "TLK 5100" in result
        assert "brak danych operacyjnych" in result

    def test_without_stations_dict(self):
        api = MockPKPApi()
        train = api.find_train("EIC", "1400", date(2026, 3, 5))
        result = format_delay_response(train)
        assert "Stacja #" in result


# --- Webhook Tests ---

class TestWebhook:
    def setup_method(self):
        self.mock_api = MockPKPApi()

        import app as app_module
        app_module.pkp = self.mock_api
        app_module.stations_dict = MOCK_STATIONS
        self.client = TestClient(app_module.app)

    def test_health(self):
        resp = self.client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}

    def test_empty_message(self):
        resp = self.client.post("/webhook", data={"Body": ""})
        assert resp.status_code == 200
        assert "Wyslij numer pociagu" in resp.text

    def test_help(self):
        resp = self.client.post("/webhook", data={"Body": "pomoc"})
        assert resp.status_code == 200
        assert "EIC 1400" in resp.text

    def test_invalid_message(self):
        resp = self.client.post("/webhook", data={"Body": "hello"})
        assert resp.status_code == 200
        assert "Nie rozpoznano" in resp.text

    def test_valid_train_delayed(self):
        resp = self.client.post("/webhook", data={"Body": "EIC 1400"})
        assert resp.status_code == 200
        assert "Opoznienie" in resp.text

    def test_valid_train_punctual(self):
        resp = self.client.post("/webhook", data={"Body": "IC 5300"})
        assert resp.status_code == 200
        assert "Punktualnie" in resp.text

    def test_nonexistent_train(self):
        resp = self.client.post("/webhook", data={"Body": "IC 9999"})
        assert resp.status_code == 200
        assert "Nie znaleziono" in resp.text

    def test_response_is_twiml(self):
        resp = self.client.post("/webhook", data={"Body": "EIC 1400"})
        assert "application/xml" in resp.headers["content-type"]
        assert "<Response>" in resp.text
        assert "<Message>" in resp.text
