# Conflict Nexus · Browser interface

24 December 2026 · [Live application](https://sebastienspiess.ch/nexus/)

Group nearby areas at each zoom level and compare the last four reported weeks with the preceding four.

A numbered marker counts grouped administrative areas. It does not count incidents. Reporting changes can affect the trend. Gaps in a weekly series prevent the comparison.

## Integration and manual check

This directory holds the project interface. Keep its URL paths when integrating it. It needs a compatible data service or local fixtures. The website's navigation, background jobs, full translation service, provider datasets and hosting configuration are outside this package. The older archived application remains separate.

Serve `assets/` at `/assets/`. Render `nexus/templates/nexus.html` with Flask at `/nexus/` using the request context. The application reads options, dashboard, status and time series under `/nexus/api/`. The archive's older backend may lack these routes. The browser module receives Leaflet layers, grouped rows with area coordinates, and weekly totals. The optional background uses rings from a separately supplied `/assets/cyber-continents.bf5287202d.json` file.

Open a numbered marker, inspect its area list and zoom in. Change from event counts to reported deaths. The legend and comparison should follow the selected metric.

The basemap is off by default. To use a permitted public layer, set `window.observatoryTiles.dark` to its tile URL template and `window.observatoryTiles.options` to its Leaflet settings including attribution before the map initializes. Keep private credentials out of browser code. The page uses Leaflet 1.9.4 from unpkg.

For German controls append `?read=de`.

## Integrity

From this directory on a system with GNU coreutils, run `sha256sum -c SHA256SUMS`. The hashes cover the UTF-8 files in this directory with LF line endings, except the manifest itself. Older manifests refer to their original snapshots. Data providers retain their respective rights.
