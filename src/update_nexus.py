#!/usr/bin/env python3
from __future__ import annotations

import csv
import glob
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import http.cookiejar
import re
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

BASE = Path(os.environ.get("NEXUS_BASE_DIR", "/var/www/nexus"))
DB = BASE / "conflicts.db"
STATUS = BASE / "update_status.json"
INCOMING = Path(os.environ.get("NEXUS_INCOMING_DIR", "/var/lib/nexus/incoming"))
BACKUPS = Path(os.environ.get("NEXUS_BACKUP_DIR", "/var/lib/nexus/backups"))
REQUIRED = {"week", "region", "country", "admin1", "event_type", "sub_event_type", "events", "fatalities", "centroid_latitude", "centroid_longitude"}
COLUMNS = ("week", "region", "country", "admin1", "event_type", "sub_event_type", "events", "fatalities", "population_exposure", "disorder_type", "centroid_latitude", "centroid_longitude")
ACLED_CREDENTIALS = Path(os.environ.get("ACLED_CREDENTIALS_FILE", "/etc/nexus-acled-credentials.json"))
START_DATE = date.fromisoformat(os.environ.get("NEXUS_START_DATE", "2019-01-01"))
AGGREGATE_PAGES = (
    "aggregated-data-africa",
    "aggregated-data-asia-pacific",
    "aggregated-data-europe-and-central-asia",
    "aggregated-data-latin-america-caribbean",
    "aggregated-data-middle-east",
    "aggregated-data-united-states-canada",
)
TRANSFORMATIONS = {"swapped_centroids": 0, "exact_duplicate_rows_removed": 0}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def checksum(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_status(state, **fields):
    STATUS.write_text(json.dumps({"status": state, "checked_at": now(), **fields}, indent=2) + "\n", encoding="utf-8")


def authenticated_acled_opener():
    if not ACLED_CREDENTIALS.exists():
        return None
    if ACLED_CREDENTIALS.stat().st_mode & 0o077:
        raise ValueError("ACLED credentials file permissions must be 0600")
    credentials = json.loads(ACLED_CREDENTIALS.read_text(encoding="utf-8"))
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    request = urllib.request.Request(
        "https://acleddata.com/user/login?_format=json",
        data=json.dumps({"name": credentials["username"], "pass": credentials["password"]}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "Global-Conflict-Nexus/2.0"},
    )
    with opener.open(request, timeout=60) as response:
        payload = json.load(response)
    if not (payload.get("current_user") or {}).get("uid"):
        raise ValueError("myACLED session authentication failed")
    return opener


def discover_acled_workbooks(opener):
    sources = []
    for slug in AGGREGATE_PAGES:
        page_url = "https://acleddata.com/aggregated/" + slug
        request = urllib.request.Request(page_url, headers={"User-Agent": "Global-Conflict-Nexus/2.0"})
        with opener.open(request, timeout=60) as response:
            html = response.read().decode("utf-8", "replace")
        matches = re.findall(r'''href=["']([^"']+\.xlsx(?:\?[^"']*)?)["']''', html, flags=re.I)
        matches = [urllib.request.urljoin(page_url, item) for item in matches if "/system/files/" in item]
        if len(set(matches)) != 1:
            raise ValueError(f"expected exactly one ACLED workbook for {slug}, found {len(set(matches))}")
        sources.append(next(iter(set(matches))))
    return sources


def download_sources(directory: Path):
    urls = [item for item in os.environ.get("ACLED_AGGREGATED_URLS", "").split() if item]
    token = os.environ.get("ACLED_BEARER_TOKEN", "")
    opener = None
    if not urls:
        opener = authenticated_acled_opener()
        if opener:
            urls = discover_acled_workbooks(opener)
    paths = []
    for index, url in enumerate(urls, 1):
        request = urllib.request.Request(url, headers={"User-Agent": "Global-Conflict-Nexus/2.0"})
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        suffix = ".xlsx" if ".xlsx" in url.lower() else ".csv"
        target = directory / f"source-{index}{suffix}"
        source_opener = opener or urllib.request.build_opener()
        with source_opener.open(request, timeout=180) as response, target.open("wb") as output:
            shutil.copyfileobj(response, output)
        if target.stat().st_size < 100:
            raise ValueError(f"Downloaded source {index} is unexpectedly small")
        paths.append(target)
    return paths


def normalize_header(value):
    return value.strip().lower().replace(" ", "_").replace("-", "_").replace(";", "")


def parse_int(value, name):
    number = int(float(str(value or "0").replace(",", ".")))
    if number < 0:
        raise ValueError(f"negative {name}")
    return number


def parse_float(value, name, minimum, maximum):
    number = float(str(value).replace(",", "."))
    if not minimum <= number <= maximum:
        raise ValueError(f"invalid {name}")
    return number


def normalized_centroid(latitude_value, longitude_value):
    latitude = float(str(latitude_value).replace(",", "."))
    longitude = float(str(longitude_value).replace(",", "."))
    if not -90 <= latitude <= 90 and -90 <= longitude <= 90 and -180 <= latitude <= 180:
        latitude, longitude = longitude, latitude
        TRANSFORMATIONS["swapped_centroids"] += 1
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("invalid centroid")
    return latitude, longitude


def rows_from_csv(path: Path):
    with path.open("r", encoding="utf-8-sig", errors="strict", newline="") as handle:
        sample = handle.read(8192)
        handle.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        reader = csv.DictReader(handle, dialect=dialect)
        reader.fieldnames = [normalize_header(item) for item in (reader.fieldnames or [])]
        names = set(reader.fieldnames)
        aliases = {"population_best": "population_exposure", "population_exposed": "population_exposure"}
        if not REQUIRED.issubset(names):
            raise ValueError(f"{path.name}: missing required columns {sorted(REQUIRED - names)}")
        for source in reader:
            row = {normalize_header(key): value for key, value in source.items()}
            for old, new in aliases.items():
                if old in row and new not in row:
                    row[new] = row[old]
            week_date = date.fromisoformat(row["week"][:10])
            if week_date < START_DATE:
                continue
            week = week_date.isoformat()
            yield (
                week, row.get("region", "").strip() or None, row.get("country", "").strip() or None,
                row.get("admin1", "").strip() or None, row.get("event_type", "").strip() or None,
                row.get("sub_event_type", "").strip() or None, parse_int(row.get("events"), "events"),
                parse_int(row.get("fatalities"), "fatalities"), row.get("population_exposure") or None,
                row.get("disorder_type", "").strip() or None,
                parse_float(row.get("centroid_latitude"), "latitude", -90, 90),
                parse_float(row.get("centroid_longitude"), "longitude", -180, 180),
            )


def rows_from_workbook(path: Path):
    from openpyxl import load_workbook

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if len(workbook.worksheets) != 1:
            raise ValueError(f"{path.name}: expected one worksheet")
        sheet = workbook.worksheets[0]
        sheet.reset_dimensions()
        rows = sheet.iter_rows(values_only=True)
        header = [normalize_header(str(value or "")) for value in next(rows, ())]
        names = set(header)
        if not REQUIRED.issubset(names):
            raise ValueError(f"{path.name}: missing required columns {sorted(REQUIRED - names)}")
        for values in rows:
            row = dict(zip(header, values))
            raw_week = row.get("week")
            week_date = raw_week.date() if isinstance(raw_week, datetime) else date.fromisoformat(str(raw_week)[:10])
            if week_date < START_DATE:
                continue
            try:
                latitude, longitude = normalized_centroid(row.get("centroid_latitude"), row.get("centroid_longitude"))
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"{path.name}: invalid centroid for {row.get('country')}/{row.get('admin1')} "
                    f"week {week_date.isoformat()} (lat={row.get('centroid_latitude')!r}, "
                    f"lon={row.get('centroid_longitude')!r})"
                ) from error
            yield (
                week_date.isoformat(), str(row.get("region") or "").strip() or None,
                str(row.get("country") or "").strip() or None, str(row.get("admin1") or "").strip() or None,
                str(row.get("event_type") or "").strip() or None,
                str(row.get("sub_event_type") or "").strip() or None,
                parse_int(row.get("events"), "events"), parse_int(row.get("fatalities"), "fatalities"),
                row.get("population_exposure"), str(row.get("disorder_type") or "").strip() or None,
                latitude, longitude,
            )
    finally:
        workbook.close()


def rows_from_source(path: Path):
    return rows_from_workbook(path) if path.suffix.lower() == ".xlsx" else rows_from_csv(path)


def build_database(sources, target: Path):
    TRANSFORMATIONS["swapped_centroids"] = 0
    TRANSFORMATIONS["exact_duplicate_rows_removed"] = 0
    connection = sqlite3.connect(target)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("CREATE TABLE conflicts (week TEXT NOT NULL, region TEXT, country TEXT, admin1 TEXT, event_type TEXT, sub_event_type TEXT, events INTEGER NOT NULL CHECK(events>=0), fatalities INTEGER NOT NULL CHECK(fatalities>=0), population_exposure TEXT, disorder_type TEXT, centroid_latitude REAL NOT NULL CHECK(centroid_latitude BETWEEN -90 AND 90), centroid_longitude REAL NOT NULL CHECK(centroid_longitude BETWEEN -180 AND 180))")
    insert = f"INSERT INTO conflicts ({','.join(COLUMNS)}) VALUES ({','.join('?' for _ in COLUMNS)})"
    for source in sources:
        connection.executemany(insert, rows_from_source(source))
    group_columns = ",".join(COLUMNS)
    duplicate_rows = connection.execute(
        f"SELECT COALESCE(SUM(c-1),0) FROM (SELECT COUNT(*) c FROM conflicts GROUP BY {group_columns} HAVING COUNT(*)>1)"
    ).fetchone()[0]
    if duplicate_rows:
        connection.execute(
            f"DELETE FROM conflicts WHERE rowid NOT IN (SELECT MIN(rowid) FROM conflicts GROUP BY {group_columns})"
        )
        TRANSFORMATIONS["exact_duplicate_rows_removed"] = int(duplicate_rows)
    connection.executescript("CREATE INDEX idx_region ON conflicts(region); CREATE INDEX idx_country ON conflicts(country); CREATE INDEX idx_week ON conflicts(week); CREATE INDEX idx_event_type ON conflicts(event_type); CREATE INDEX idx_disorder_type ON conflicts(disorder_type); CREATE INDEX idx_region_week ON conflicts(region,week); CREATE INDEX idx_country_week ON conflicts(country,week);")
    stats = dict(zip(("aggregate_rows", "reported_events", "reported_fatalities", "countries", "regions", "first_week", "last_week"), connection.execute("SELECT COUNT(*),SUM(events),SUM(fatalities),COUNT(DISTINCT country),COUNT(DISTINCT region),MIN(week),MAX(week) FROM conflicts").fetchone()))
    if stats["aggregate_rows"] < 1000 or not stats["last_week"]:
        raise ValueError("candidate dataset is incomplete")
    if len(sources) == len(AGGREGATE_PAGES) and (stats["countries"] < 200 or stats["regions"] < 15):
        raise ValueError("authenticated global candidate does not meet geographic completeness thresholds")
    stats["transformations"] = dict(TRANSFORMATIONS)
    integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise ValueError(f"SQLite integrity check failed: {integrity}")
    connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    connection.execute("PRAGMA journal_mode=DELETE")
    connection.close()
    return stats


def main():
    INCOMING.mkdir(parents=True, exist_ok=True)
    BACKUPS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".nexus-update-", dir=BASE) as temp_name:
        temporary = Path(temp_name)
        sources = download_sources(temporary)
        if not sources:
            sources = [Path(path) for path in sorted(glob.glob(str(INCOMING / "*.csv")))]
        if not sources:
            write_status("not_configured", message="No ACLED source URLs or incoming CSV files configured; live artifact retained.")
            return 0
        candidate = temporary / "conflicts.candidate.db"
        stats = build_database(sources, candidate)
        previous = None
        if DB.exists():
            old = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
            previous = dict(zip(("aggregate_rows", "reported_events", "reported_fatalities", "last_week"), old.execute("SELECT COUNT(*),SUM(events),SUM(fatalities),MAX(week) FROM conflicts").fetchone()))
            old.close()
            if stats["last_week"] < previous["last_week"]:
                raise ValueError("candidate coverage ends before live coverage")
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            shutil.copy2(DB, BACKUPS / f"conflicts-{stamp}.db")
        os.replace(candidate, DB)
        os.chmod(DB, 0o644)
        backups = sorted(BACKUPS.glob("conflicts-*.db"), reverse=True)
        for stale in backups[3:]:
            stale.unlink()
        write_status("updated", artifact_sha256=checksum(DB), statistics=stats, previous_statistics=previous, source_files=[{"name": item.name, "sha256": checksum(item)} for item in sources])
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        write_status("failed", error=str(error))
        print(f"Nexus update failed: {error}", file=sys.stderr)
        raise
