# Changelog

## 2026-12-24 · Browser interface

Group nearby areas at each zoom level and compare the last four reported weeks with the preceding four. See [the integration notes](interface/README.md) for the required data and a manual check. Earlier release files remain in place.

## 2.2.0 — 2026-09-09 (live deployment)

### Method and data handling
- Equal Saturday-week counts for year comparisons, with explicit windows. Incomplete years are not compared with full years. No claim of matched reporting coverage or exact calendar-year totals.
- The six authenticated regional files were fetched and checked. 151 conflicting keys occur in International Waters (150) and Antarctica (1). Each appears once per contributing workbook, with some conflicting values across files. Event-level disjointness cannot be established from these aggregates.
- 302 conflicting rows are quarantined from analytical sums and filtered exports, not deleted from the source table. Their unreconciled bookkeeping totals are 2,434 events and 2,367 fatalities over full coverage. These are not confirmed unique events/deaths.
- All raw source rows and totals after the existing identical-row collapse match the previous live artifact. Data coverage remains week starts 2019-01-05 through 2026-08-29 (last week ends 2026-09-04).
- The current evidence registry and Methods metadata are generated from the current artifact, including quarantine quantities and SHA-256. The existing DOI remains an archive of 2.1.0.

### Interface
- Weekly gaps retain their real date positions and are not silently converted to zero.
- Expandable weekly values accompany the chart.
- Latest-request guard, cancellation and a consistent dashboard response prevent mixed selections. Failed requests retain the previous applied selection and exports with a visible message.
- Source-week end and weekly update status replace the ambiguous live-data claim.

### Import safeguards
- Reject missing, negative, fractional or non-finite counts; require Saturday week starts.
- Preserve supported population-exposure aliases in Excel as well as CSV; never sum exposure.
- Stop automatic publication for earlier/later coverage loss, declines greater than 5% in main counts or geographic counts, or new repeated keys. The 5% boundary is an operational review trigger, not a statistical error test.
- Update status is replaced atomically; failed refreshes retain the last-success timestamp.

### Validation scope
- 12 Python regression tests; JavaScript syntax and mocked race/error/chart tests.
- Full six-workbook rebuild, previous raw-total comparison, selected-year map/summary/time-series reconciliation and evidence/method hash consistency.
- No claim of exhaustive browser visual QA or provider reconciliation of the quarantined records.

**Documentation scope:** This entry documents the live 2.2.0 deployment. This documentation-only commit does not synchronize the repository's application sources, change the archived 2.1.0 release, or publish a new Zenodo deposit. Earlier source snapshots and manifests retain their stated scope.

Live verification: [Nexus](https://sebastienspiess.ch/nexus/), [current evidence](https://sebastienspiess.ch/nexus/api/evidence), [methods](https://sebastienspiess.ch/nexus/methods/), [website changelog](https://sebastienspiess.ch/changelog/#nexus-220).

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
