from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request, send_from_directory


BASE_DIR = Path(os.environ.get("NEXUS_BASE_DIR", "/var/www/nexus"))
DB_PATH = Path(os.environ.get("NEXUS_DB_PATH", BASE_DIR / "conflicts.db"))
EVIDENCE_PATH = BASE_DIR / "evidence_registry.json"
RELEASE_PATH = BASE_DIR / "release.json"
UPDATE_STATUS_PATH = BASE_DIR / "update_status.json"

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


def get_db() -> sqlite3.Connection:
    connection = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only = ON")
    return connection


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_iso_date(value: str | None, field: str) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        abort(400, description=f"Invalid {field}; expected YYYY-MM-DD")


def filters_from_request() -> dict[str, str]:
    allowed = ("region", "country", "disorder_type", "event_type", "sub_event_type")
    result = {name: request.args.get(name, "").strip() for name in allowed}
    result["start"] = parse_iso_date(request.args.get("start"), "start") or ""
    result["end"] = parse_iso_date(request.args.get("end"), "end") or ""
    year = request.args.get("year", "").strip()
    if year:
        if not (len(year) == 4 and year.isdigit() and 1900 <= int(year) <= 2200):
            abort(400, description="Invalid year")
        result["start"] = f"{year}-01-01"
        result["end"] = f"{year}-12-31"
    if result["start"] and result["end"] and result["start"] > result["end"]:
        abort(400, description="start must not be after end")
    return result


def where_clause(filters: dict[str, str], *, omit_dates: bool = False) -> tuple[str, list[str]]:
    clauses: list[str] = []
    params: list[str] = []
    for column in ("region", "country", "disorder_type", "event_type", "sub_event_type"):
        if filters.get(column):
            clauses.append(f"{column} = ?")
            params.append(filters[column])
    if not omit_dates:
        if filters.get("start"):
            clauses.append("week >= ?")
            params.append(filters["start"])
        if filters.get("end"):
            clauses.append("week <= ?")
            params.append(filters["end"])
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def previous_period(filters: dict[str, str]) -> tuple[str, str] | None:
    if not filters.get("start") or not filters.get("end"):
        return None
    start = date.fromisoformat(filters["start"])
    end = date.fromisoformat(filters["end"])
    days = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=days - 1)
    return previous_start.isoformat(), previous_end.isoformat()


def select_one(connection: sqlite3.Connection, sql: str, params=()) -> dict:
    row = connection.execute(sql, params).fetchone()
    return dict(row) if row else {}


def pct_change(current: int | float, previous: int | float) -> float | None:
    if not previous:
        return None
    return round((current - previous) * 100 / previous, 1)


@app.after_request
def response_headers(response: Response) -> Response:
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "public, max-age=120, stale-while-revalidate=300"
        response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/")
def index():
    return render_template("nexus.html")


@app.get("/methods/")
def methods():
    return render_template("methods.html")


@app.get("/evidence.json")
def evidence_file():
    return send_from_directory(BASE_DIR, "evidence_registry.json", mimetype="application/json")


@app.get("/api/options")
def options():
    connection = get_db()
    result = {
        "regions": [row[0] for row in connection.execute("SELECT DISTINCT region FROM conflicts WHERE region IS NOT NULL ORDER BY region")],
        "countries": [dict(row) for row in connection.execute("SELECT DISTINCT region, country FROM conflicts WHERE country IS NOT NULL ORDER BY region, country")],
        "disorder_types": [row[0] for row in connection.execute("SELECT DISTINCT disorder_type FROM conflicts WHERE disorder_type IS NOT NULL ORDER BY disorder_type")],
        "event_types": [row[0] for row in connection.execute("SELECT DISTINCT event_type FROM conflicts WHERE event_type IS NOT NULL ORDER BY event_type")],
        "sub_event_types": [dict(row) for row in connection.execute("SELECT DISTINCT event_type, sub_event_type FROM conflicts WHERE sub_event_type IS NOT NULL ORDER BY event_type, sub_event_type")],
        "years": [row[0] for row in connection.execute("SELECT DISTINCT substr(week,1,4) FROM conflicts ORDER BY 1")],
    }
    connection.close()
    return jsonify(result)


@app.get("/api/summary")
def summary():
    filters = filters_from_request()
    where, params = where_clause(filters)
    connection = get_db()
    current = select_one(
        connection,
        f"""SELECT COALESCE(SUM(events),0) reported_events,
                   COALESCE(SUM(fatalities),0) reported_fatalities,
                   COUNT(*) aggregate_rows,
                   COUNT(DISTINCT country) countries,
                   COUNT(DISTINCT country || '|' || COALESCE(admin1,'')) admin1_areas,
                   MIN(week) first_week, MAX(week) last_week
            FROM conflicts{where}""",
        params,
    )
    previous = None
    bounds = previous_period(filters)
    if bounds:
        previous_filters = dict(filters, start=bounds[0], end=bounds[1])
        previous_where, previous_params = where_clause(previous_filters)
        previous = select_one(
            connection,
            f"SELECT COALESCE(SUM(events),0) reported_events, COALESCE(SUM(fatalities),0) reported_fatalities FROM conflicts{previous_where}",
            previous_params,
        )
    connection.close()
    current["fatalities_per_100_events"] = round(current["reported_fatalities"] * 100 / current["reported_events"], 2) if current["reported_events"] else None
    comparison = None
    if previous:
        comparison = {
            **previous,
            "period": {"start": bounds[0], "end": bounds[1]},
            "event_change_percent": pct_change(current["reported_events"], previous["reported_events"]),
            "fatality_change_percent": pct_change(current["reported_fatalities"], previous["reported_fatalities"]),
        }
    return jsonify({"filters": filters, "current": current, "previous": comparison})


@app.get("/api/map")
def map_data():
    filters = filters_from_request()
    where, params = where_clause(filters)
    connection = get_db()
    rows = [dict(row) for row in connection.execute(
        f"""SELECT region, country, admin1, event_type,
                   ROUND(AVG(centroid_latitude),5) lat,
                   ROUND(AVG(centroid_longitude),5) lon,
                   SUM(events) reported_events,
                   SUM(fatalities) reported_fatalities,
                   MIN(week) first_week, MAX(week) last_week
            FROM conflicts{where}
            GROUP BY region, country, admin1, event_type, centroid_latitude, centroid_longitude
            ORDER BY reported_events DESC""",
        params,
    )]
    connection.close()
    return jsonify({"filters": filters, "unit": "weekly Admin-1 aggregate", "locations": rows})


@app.get("/api/timeseries")
def timeseries():
    filters = filters_from_request()
    where, params = where_clause(filters)
    connection = get_db()
    rows = [dict(row) for row in connection.execute(
        f"""SELECT week, SUM(events) reported_events, SUM(fatalities) reported_fatalities
            FROM conflicts{where} GROUP BY week ORDER BY week""",
        params,
    )]
    connection.close()
    return jsonify({"filters": filters, "frequency": "week", "series": rows})


@app.get("/api/types")
def types():
    filters = filters_from_request()
    where, params = where_clause(filters)
    connection = get_db()
    rows = [dict(row) for row in connection.execute(
        f"""SELECT event_type, SUM(events) reported_events, SUM(fatalities) reported_fatalities
            FROM conflicts{where} GROUP BY event_type ORDER BY reported_events DESC""",
        params,
    )]
    connection.close()
    return jsonify({"filters": filters, "event_types": rows})


@app.get("/api/admin1")
def admin1_rank():
    filters = filters_from_request()
    where, params = where_clause(filters)
    limit = min(max(request.args.get("limit", 12, type=int), 1), 100)
    connection = get_db()
    rows = [dict(row) for row in connection.execute(
        f"""SELECT region, country, admin1, SUM(events) reported_events,
                   SUM(fatalities) reported_fatalities, COUNT(DISTINCT week) active_weeks
            FROM conflicts{where}
            GROUP BY region, country, admin1 ORDER BY reported_events DESC LIMIT ?""",
        [*params, limit],
    )]
    connection.close()
    return jsonify({"filters": filters, "areas": rows})


def export_rows(filters: dict[str, str]):
    where, params = where_clause(filters)
    connection = get_db()
    rows = [dict(row) for row in connection.execute(
        f"""SELECT week, region, country, admin1, disorder_type, event_type, sub_event_type,
                   events AS reported_events, fatalities AS reported_fatalities,
                   population_exposure, centroid_latitude, centroid_longitude
            FROM conflicts{where}
            ORDER BY week, region, country, admin1, event_type, sub_event_type""",
        params,
    )]
    connection.close()
    return rows


@app.get("/api/export.json")
def export_json():
    filters = filters_from_request()
    return jsonify({"metadata": {"unit": "weekly Admin-1 aggregate", "filters": filters}, "data": export_rows(filters)})


@app.get("/api/export.csv")
def export_csv():
    filters = filters_from_request()
    rows = export_rows(filters)
    columns = list(rows[0]) if rows else ["week", "region", "country", "admin1", "disorder_type", "event_type", "sub_event_type", "reported_events", "reported_fatalities", "population_exposure", "centroid_latitude", "centroid_longitude"]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=nexus-selection.csv"})


@app.get("/api/status")
def status():
    connection = get_db()
    stats = select_one(connection, "SELECT COUNT(*) aggregate_rows, COALESCE(SUM(events),0) reported_events, COUNT(DISTINCT country) countries, MIN(week) first_observation, MAX(week) last_observation FROM conflicts")
    connection.close()
    release = json.loads(RELEASE_PATH.read_text(encoding="utf-8")) if RELEASE_PATH.exists() else {}
    update_status = json.loads(UPDATE_STATUS_PATH.read_text(encoding="utf-8")) if UPDATE_STATUS_PATH.exists() else {
        "status": "not_configured",
        "message": "Automated ACLED refresh is not configured; the published snapshot remains unchanged."
    }
    payload = {
        "status": "online",
        "classification": "observed weekly Admin-1 aggregates",
        "source": "ACLED aggregated data",
        # Backwards-compatible field consumed by the observatory portal.
        "records": stats["aggregate_rows"],
        "database_updated": datetime.fromtimestamp(DB_PATH.stat().st_mtime, timezone.utc).isoformat(),
        "database_sha256": sha256(DB_PATH),
        **stats,
        "release": release,
        "update": update_status,
    }
    return jsonify(payload)


@app.get("/api/evidence")
def evidence():
    if not EVIDENCE_PATH.exists():
        abort(404)
    return jsonify(json.loads(EVIDENCE_PATH.read_text(encoding="utf-8")))


# Compatibility endpoints retained for existing links.
@app.get("/api/regions")
def regions_compat():
    return jsonify(options().get_json()["regions"])


@app.get("/api/countries")
def countries_compat():
    region = request.args.get("region", "").strip()
    connection = get_db()
    if region:
        rows = connection.execute("SELECT DISTINCT country FROM conflicts WHERE region = ? AND country IS NOT NULL ORDER BY country", (region,))
    else:
        rows = connection.execute("SELECT DISTINCT country FROM conflicts WHERE country IS NOT NULL ORDER BY country")
    result = [row[0] for row in rows]
    connection.close()
    return jsonify(result)


@app.get("/api/conflicts")
def conflicts_compat():
    filters = filters_from_request()
    return jsonify(export_rows(filters))


@app.errorhandler(400)
def bad_request(error):
    return jsonify({"error": "bad_request", "message": error.description}), 400


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("NEXUS_PORT", "5001")))
