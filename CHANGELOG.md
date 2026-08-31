# Changelog

## 2.1.0 — 2026-08-30

- Expanded coverage from an incomplete snapshot to six authenticated official ACLED regional aggregate workbooks.
- Increased coverage to 244 countries or territories and 18 ACLED regions.
- Corrected event totals to sum the source `EVENTS` field instead of counting aggregate rows.
- Removed the former unqualified 10,000-row API truncation.
- Added server-side summary, map, time-series, event-type, Admin-1, CSV and JSON endpoints.
- Added equal-length previous-period comparisons.
- Added responsive full-map interface, country and classification filters, rankings and scientific caveats.
- Added methods page, evidence registry, release status and cryptographic provenance.
- Added authenticated weekly update discovery, integrity validation, atomic replacement and rollback.
- Added deterministic handling and reporting of exact regional overlap rows and reversed Cook Islands centroid fields.
- Migrated production serving from the Flask development server to a hardened Gunicorn service.

