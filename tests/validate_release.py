from __future__ import annotations

import os
import sqlite3
from pathlib import Path

os.environ.setdefault("NEXUS_BASE_DIR", str(Path(__file__).resolve().parent))
os.environ.setdefault("NEXUS_DB_PATH", str(Path(__file__).resolve().parent / "conflicts.db"))

from nexus_app import app  # noqa: E402


def expected_europe_2022() -> tuple[int, int, int]:
    db = sqlite3.connect(os.environ["NEXUS_DB_PATH"])
    row = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(events),0), COALESCE(SUM(fatalities),0) "
        "FROM conflicts WHERE region=? AND substr(week,1,4)=?",
        ("Europe", "2022"),
    ).fetchone()
    db.close()
    return tuple(int(value) for value in row)


def main() -> None:
    client = app.test_client()
    aggregate_rows, events, fatalities = expected_europe_2022()
    summary = client.get("/api/summary?region=Europe&year=2022")
    assert summary.status_code == 200, summary.data
    current = summary.get_json()["current"]
    assert current["aggregate_rows"] == aggregate_rows
    assert current["reported_events"] == events
    assert current["reported_fatalities"] == fatalities
    map_data = client.get("/api/map?region=Europe&year=2022")
    assert map_data.status_code == 200
    assert sum(int(row["reported_events"]) for row in map_data.get_json()["locations"]) == events

    for endpoint in ("/api/options", "/api/status", "/api/evidence", "/methods/", "/evidence.json"):
        response = client.get(endpoint)
        assert response.status_code == 200, (endpoint, response.status_code)

    bad = client.get("/api/summary?year=20xx")
    assert bad.status_code == 400
    print(f"PASS Europe 2022: {aggregate_rows} aggregates, {events} events, {fatalities} fatalities")


if __name__ == "__main__":
    main()
