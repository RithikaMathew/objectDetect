# Site coverage and Lakemont audit — November 23, 2026

{
  "entries": 180,
  "named_gis_sites": 96,
  "entry_statuses": {
    "ambiguous_candidates": 11,
    "single_name_candidate": 132,
    "weak_corridor_candidate": 11,
    "unmatched": 26
  },
  "site_statuses": {
    "single_candidate_archive_group": 83,
    "ambiguous_or_weak_archive_only": 10,
    "no_saved_candidate": 3
  },
  "verified_physical_matches": 0,
  "archive_entries": 179,
  "study_or_reference_only_entries": 1
}

83 GIS sites have at least one single-name archive candidate,10 only ambiguous/weak candidates,3 no saved candidate. None are independently verified physical camera matches. The180 evidence rows include179 archive groups and one speed-reference-only row; 26 rows (19 distinct labels) have no curated GIS candidate.

No saved GIS candidate linkage: US17/92 Maitland(ID53), Shingle Creek Trail JYP(ID68), Shingle Creek Trail Obama Pkwy(ID69). Similarly named but unresolved recordings are retained on the unmatched side; missing linkage is not proof missing footage.

See [all180 entries / all96 sites](CROSSWALK.md), [48 Lakemont hours](LAKEMONT.md), and [26-site reconciliation](OTHER_SITES.md). Machine-readable CSVs and coverage.json contain paths, row references and source SHA-256. All hashed original input files remained unchanged.

SSH reusable session unavailable; no fresh remote existence/decode/clock check performed.

No GIS/Excel correction, inference, model change, speed change or new calibration.

Verification:224 Python tests passed (four existing FastAPI lifespan warnings), Vite
build passed, read-only live browser verified180-entry /96-site crosswalk, unmatched
filter26,48 Lakemont hours, May2 totals108 bicycles /104 pedestrians,26-site table
and full JSON download. Website: Overview → Archive and study evidence → Coverage
& hourly counts. Source GIS/Excel/inventory hashes remained unchanged.
