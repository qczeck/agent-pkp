import json
import os
import requests
from datetime import date, datetime

CACHE_DIR = os.path.dirname(__file__) or "."

CATEGORY_TO_CARRIERS = {
    "EIC": ["IC"], "EIP": ["IC"], "IC": ["IC"], "TLK": ["IC"], "MP": ["IC"],
    "KM": ["KM"], "KS": ["KS"], "PR": ["PR"], "WKD": ["WKD"], "SKM": ["SKM"],
}


def _load_json_cache(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def _save_json_cache(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


class PKPApi:
    BASE_URL = "https://pdp-api.plk-sa.pl/api/v1"

    def __init__(self, api_key: str):
        self.session = requests.Session()
        self.session.headers.update({"X-Api-Key": api_key})
        # In-memory cache: "CAT:NUM" -> {scheduleId, orderId}
        self._train_lookup: dict[str, dict] = {}
        self._load_train_lookup()

    def _train_lookup_path(self):
        return os.path.join(CACHE_DIR, "train_lookup.json")

    def _load_train_lookup(self):
        data = _load_json_cache(self._train_lookup_path())
        if data:
            self._train_lookup = data

    def _save_train_lookup(self):
        _save_json_cache(self._train_lookup_path(), self._train_lookup)

    def _get(self, path: str) -> dict:
        resp = self.session.get(f"{self.BASE_URL}{path}")
        resp.raise_for_status()
        return resp.json()

    def get_stations_dict(self) -> dict:
        path = os.path.join(CACHE_DIR, "stations_cache.json")
        cached = _load_json_cache(path)
        if cached:
            return {int(k): v for k, v in cached.items()}
        data = self._get("/dictionaries/stations")
        stations = data.get("stations", [])
        result = {s["id"]: s["name"] for s in stations if "id" in s and "name" in s}
        _save_json_cache(path, {str(k): v for k, v in result.items()})
        return result

    def find_train(self, category: str | None, number: str, dt: date = None) -> dict | None:
        """Find a train. Checks lookup cache first (2 API calls), falls back to sequential search."""
        if dt is None:
            dt = date.today()

        # Try cached lookup - just 2 API calls
        for key in [f"{category}:{number}" if category else None, f":{number}"]:
            if key and key in self._train_lookup:
                info = self._train_lookup[key]
                result = self._fetch_train_data(info["scheduleId"], info["orderId"], dt)
                if result:
                    cat = result["schedule"].get("commercialCategorySymbol", "")
                    if not category or cat == category:
                        return result

        # Not cached - search through routes sequentially
        data = self._get(f"/schedules/routes/{dt.isoformat()}")
        routes = data.get("routes", [])

        if category and category in CATEGORY_TO_CARRIERS:
            carriers = CATEGORY_TO_CARRIERS[category]
            routes = [r for r in routes if r.get("carrierCode") in carriers]

        for route in routes:
            sid, oid = route["scheduleId"], route["orderId"]
            try:
                sched = self._get(f"/schedules/route/{sid}/{oid}")
            except requests.HTTPError as e:
                if e.response.status_code == 429:
                    raise
                continue
            nat_num = str(sched.get("nationalNumber", ""))
            cat = sched.get("commercialCategorySymbol", "")

            if nat_num == number and (not category or cat == category):
                self._train_lookup[f"{cat}:{nat_num}"] = {"scheduleId": sid, "orderId": oid}
                self._train_lookup[f":{nat_num}"] = {"scheduleId": sid, "orderId": oid}
                self._save_train_lookup()
                return self._fetch_train_data(sid, oid, dt)

        return None

    def _fetch_train_data(self, schedule_id: int, order_id: int, dt: date) -> dict:
        schedule = self._get(f"/schedules/route/{schedule_id}/{order_id}")
        try:
            ops = self._get(f"/operations/train/{schedule_id}/{order_id}/{dt.isoformat()}")
        except requests.HTTPError:
            ops = None
        return {"schedule": schedule, "operations": ops,
                "scheduleId": schedule_id, "orderId": order_id}


STATUS_MAP = {
    "C": "w drodze", "S": "zaplanowany",
    "F": "zakonczony", "P": "czesciowo zakonczony",
}


def _compute_delay(schedule_stations: list, ops_station: dict) -> int | None:
    station_id = ops_station.get("stationId")
    seq = ops_station.get("plannedSequenceNumber")

    sched_stop = None
    for s in schedule_stations:
        if s.get("stationId") == station_id and s.get("orderNumber") == seq:
            sched_stop = s
            break
    if not sched_stop:
        for s in schedule_stations:
            if s.get("stationId") == station_id:
                sched_stop = s
                break
    if not sched_stop:
        return None

    actual = ops_station.get("actualDeparture") or ops_station.get("actualArrival")
    planned_str = sched_stop.get("departureTime") or sched_stop.get("arrivalTime")
    if not actual or not planned_str:
        return None

    actual_dt = datetime.fromisoformat(actual)
    planned_time = datetime.strptime(planned_str, "%H:%M:%S").time()
    planned_dt = datetime.combine(actual_dt.date(), planned_time)
    diff = (actual_dt.replace(tzinfo=None) - planned_dt).total_seconds() / 60
    return round(diff)


def format_delay_response(train_data: dict, stations_dict: dict = None) -> str:
    if not train_data:
        return "Nie znaleziono pociagu o podanym numerze."

    schedule = train_data.get("schedule", {})
    ops = train_data.get("operations")

    category = schedule.get("commercialCategorySymbol", "")
    number = schedule.get("nationalNumber", "")
    train_name = f"{category} {number}".strip()
    commercial_name = schedule.get("name", "")
    if commercial_name:
        train_name = f'{train_name} "{commercial_name}"'

    if not ops:
        return f"Pociag {train_name} - brak danych operacyjnych (moze jeszcze nie wyjechal)."

    ops_data = ops.get("data", ops)
    train_status = ops_data.get("trainStatus", "brak danych")
    status_text = STATUS_MAP.get(train_status, train_status)
    ops_stops = ops_data.get("stations", [])

    if not ops_stops:
        return f"Pociag {train_name} - status: {status_text}, brak danych o stacjach."

    schedule_stations = schedule.get("stations", [])
    lines = [f"Pociag {train_name}", f"Status: {status_text}"]

    def sname(sid):
        if stations_dict and sid in stations_dict:
            return stations_dict[sid]
        return f"Stacja #{sid}"

    last_confirmed = None
    upcoming = []
    for stop in ops_stops:
        if stop.get("isCancelled"):
            continue
        if stop.get("isConfirmed"):
            last_confirmed = stop
        else:
            upcoming.append(stop)

    if last_confirmed:
        sid = last_confirmed.get("stationId")
        delay = _compute_delay(schedule_stations, last_confirmed)
        lines.append(f"\nOstatnia potwierdzona stacja: {sname(sid)}")
        if delay is not None and delay > 0:
            lines.append(f"Opoznienie: {delay} min")
        elif delay is not None and delay == 0:
            lines.append("Punktualnie!")
        elif delay is not None and delay < 0:
            lines.append(f"Przed czasem: {abs(delay)} min")

    if upcoming:
        sid = upcoming[0].get("stationId")
        for s in schedule_stations:
            if s.get("stationId") == sid:
                planned = s.get("arrivalTime") or s.get("departureTime")
                if planned:
                    lines.append(f"\nNastepna stacja: {sname(sid)}")
                    lines.append(f"Planowany przyjazd: {planned[:5]}")
                    break
        else:
            lines.append(f"\nNastepna stacja: {sname(sid)}")

    if schedule_stations:
        lines.append(f"\nTrasa: {sname(schedule_stations[0].get('stationId'))} -> {sname(schedule_stations[-1].get('stationId'))}")

    return "\n".join(lines)
