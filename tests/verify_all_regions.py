from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

base = Path("/var/www/nexus")
os.environ["NEXUS_BASE_DIR"] = str(base)
os.environ["NEXUS_DB_PATH"] = str(base / "conflicts.db")
sys.path.insert(0, str(base))

from nexus_app import app  # noqa: E402


def main() -> None:
    db = sqlite3.connect(base / "conflicts.db")
    regions = [row[0] for row in db.execute("SELECT DISTINCT region FROM conflicts ORDER BY region")]
    years = [row[0] for row in db.execute("SELECT DISTINCT substr(week,1,4) FROM conflicts ORDER BY 1")]
    client = app.test_client()
    checked = 0
    for region in regions:
        for year in years:
            expected = db.execute(
                "SELECT COUNT(*), COALESCE(SUM(events),0), COALESCE(SUM(fatalities),0) "
                "FROM conflicts WHERE region=? AND substr(week,1,4)=?",
                (region, year),
            ).fetchone()
            response = client.get("/api/summary", query_string={"region": region, "year": year})
            assert response.status_code == 200, (region, year, response.data)
            actual = response.get_json()["current"]
            assert (actual["aggregate_rows"], actual["reported_events"], actual["reported_fatalities"]) == expected, (
                region, year, expected, actual
            )
            map_response = client.get("/api/map", query_string={"region": region, "year": year})
            assert map_response.status_code == 200, (region, year, map_response.data)
            locations = map_response.get_json()["locations"]
            assert sum(int(row["reported_events"]) for row in locations) == expected[1], (region, year, "map events")
            assert sum(int(row["reported_fatalities"]) for row in locations) == expected[2], (region, year, "map fatalities")
            checked += 1
    db.close()
    print(f"PASS {checked} region-year combinations across {len(regions)} regions and {len(years)} years")
    print("REGIONS=" + " | ".join(regions))
    print("YEARS=" + " | ".join(years))


if __name__ == "__main__":
    main()
