"""Mock PKP API client for USE_MOCK=1 mode."""

from unittest.mock import MagicMock
from requests import HTTPError
from pkp_api import PKPApi
from mock_data import MOCK_STATIONS, MOCK_ROUTES, MOCK_SCHEDULES, MOCK_OPERATIONS


class MockPKPApi(PKPApi):
    def __init__(self):
        self.session = MagicMock()
        self._train_lookup = {}

    def _get(self, path: str) -> dict:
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
        pass
