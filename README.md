# Global Conflict Nexus 2.1.0

Global Conflict Nexus is an English-language scientific web observatory for descriptive exploration of ACLED weekly Admin-1 aggregate data. It exposes reported event and fatality totals, temporal comparisons, geographic concentration, filterable exports, evidence metadata, and explicit interpretation limits.

Live application: <https://sebastienspiess.ch/nexus/>  
Archived release: <https://doi.org/10.5281/zenodo.22176463>

## Release scope

This archive preserves the application source, methods, evidence registry, validation programs, update pipeline, release metadata, and cryptographic manifests for the production release deployed on 30 August 2026.

The validated production snapshot covers 5 January 2019 through 15 August 2026 and represents 748,298 weekly Admin-1 aggregate rows, 2,577,972 reported events, 1,476,649 reported fatalities, 244 countries or territories, and 18 ACLED regions.

## Data availability and licence boundary

ACLED is the source of the underlying aggregate data. Accessed 30 August 2026 from https://acleddata.com/conflict-data/download-data-files/aggregated-data.

The ACLED workbooks and the derived `conflicts.db` database are deliberately **not redistributed** in this archive. ACLED's EULA permits publication of transformative materials only when the underlying licensed content cannot be reconstructed. Users must obtain source data directly from ACLED under their own myACLED account and applicable terms.

The archive contains SHA-256 hashes of the six exact source workbooks and of the validated production database, enabling artifact verification without redistribution.

## Scientific interpretation

- Database rows are weekly Admin-1 aggregates, not individual events.
- Reported events are calculated by summing the source `EVENTS` field.
- Reported fatalities are indicative estimates and may be revised.
- Map coordinates are Admin-1 centroids, not exact event locations.
- Results are descriptive and do not establish causality, responsibility, or risk.
- Coverage and reporting intensity vary across time and geography.

## Validation

The release validation compares every region-year API result with direct SQLite sums and separately verifies map aggregation. Version 2.1.0 passed 144 region-year combinations across 18 regions and eight years.

## Transformations

- Six official ACLED regional workbooks are combined from 2019 onward.
- 2,354 bit-identical overlap rows are removed.
- Seven Cook Islands rows with deterministically reversed latitude/longitude source columns are range-validated and swapped.
- No spatial interpolation or model-based imputation is applied.

## Citation

Use the citation in `CITATION.cff`. ACLED must also be cited as the source of the underlying data, with the access date and transformations disclosed.

## Live observatory

https://sebastienspiess.ch/nexus/
