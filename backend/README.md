# Backend

Public-mode deployment, costs, privacy and maintenance are documented in [the pilot runbook](../docs/public-pilot.md). Use `python -m app.pilot_ops serve` for a read-only pilot with one worker, no access logs and no startup downloads. Do not expose ordinary owner mode publicly. Runtime versions are recorded in `requirements-pilot.txt`; the current Linux amd64 image and recovery rehearsal passed October 5-6, including both new CelesTrak request safeguards, but actual-host/public-release gates remain.

Release checks (no source downloads): `python -m app.release_checks` validates
the runtime asset graph, language versions and Moon assets. Docker runs it on
the files actually copied into the image. `python -m app.pilot_ops verify-backup SOURCE`
checks SQLite integrity, source metadata and a logical science-record fingerprint;
`python -m app.pilot_ops restore SOURCE NEW_DESTINATION` creates and verifies a
new database, refusing overwrite. Neither command changes the running server.
These are not data-freshness guarantees. Browser pins/bookmarks require their
separate private JSON export, not a server database backup.

Release-only software evidence: run app.release_notices inside the actual Linux
image to export installed-package metadata and exact shipped notice texts.
It does not touch the database or fetch anything. Missing evidence is flagged;
an inventory is not legal clearance. See [usage and scope](../docs/release/software-notices.md).
Actual-image execution passed on October 5: 153 notice files, no collection issues,
and all export hashes verified. This is evidence, not permission to publish.

The FastAPI backend owns astronomy data-source logic for Sol System Viewer.

Owner Horizons/SBDB access now uses a shared persistent request guard and bounded
exact-query cache. Outbound requests require a real operator-controlled email in
the private SSV_JPL_CONTACT environment variable; do not commit that value.
Cached snapshots and local simulation still work without it. See
[JPL safety, configuration and terminal recovery](../docs/release/jpl-refresh-safety.md).
Public mode continues to forbid live-source refreshes. An empty owner cache cannot
bootstrap from JPL until contact configuration and source-use decisions are resolved.

Legacy satellite groups now share the catalog's persistent CelesTrak guard and
SQLite cache. Same two-hour per-group cooldown across restarts and both satellite
endpoints; shared GP pacing; first error stops all CelesTrak ingestion. Ownership
is local SATCAT enrichment only. Use `python -m app.pilot_ops catalog-refresh-status`
to inspect the guard and bounded legacy_groups status; it sends no requests.
See [CelesTrak recovery and limits](../docs/release/catalog-refresh-safety.md).
The legacy overlay is still disabled in public mode and is not modern full-catalog OMM.

The owner-only [offline Gaia pilot importer](../docs/data/gaia-pilot-catalog.md)
screens a bounded local CSV and writes a provenance-bearing JSON artifact using
the tested stellar coordinate converter. It does not download data or change the
viewer. The bundled demonstration fixture is explicitly synthetic.

It provides two complementary state paths:

The separate `/catalog` page and `/api/public-catalog` routes browse cached public artificial-object metadata and evaluate selected Earth-orbit objects locally from OMM. This is a distinct TEME frame, not a planetary-provider replacement. [Catalog documentation](../docs/data/public-artificial-catalog.md) describes refresh limits, unavailable records, source attribution and tests.

- `/api/simulation/state` requests model-supported states at explicit UTC: Sun/eight approximate solutions by default, or configured physical-center targets with development-only DE440s.
- `/api/objects` returns the latest successful JPL Horizons-backed SQLite snapshot for the wider catalog.
- `/api/orbits` samples major-body trajectories through the selected provider at explicit UTC and uses Horizons only for requested supplemental objects.

The selected provider defaults to the deterministic NASA/JPL 1800-2050 Table 1 approximation, regardless of whether a local kernel exists. Explicit development-only DE440s selection and bounded shadow comparison are documented in [provider selection](../docs/astronomy/provider-selection.md). Selection remains centralized; both state and trajectory routes receive the same injected provider. Existing badges describe the actual returned provider; shadow mode does not change them.

DE440s installation, source provenance, checksum, target definitions, and limitations are documented in `../docs/astronomy/de440.md`. The broader time and coordinate contract is documented in `../docs/astronomy/simulation-time.md`. Trajectory origins, sampling windows, terminology, and failure behavior are documented in `../docs/astronomy/trajectories.md`.

Run from Windows PowerShell or a normal terminal, not Python IDLE:

```powershell
cd C:\path\to\sol-system-viewer\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The setup command installs Skyfield for local SPK evaluation. Place the official `de440s.bsp` at `backend/data/ephemeris/de440s.bsp`; the application remains usable through the approximate fallback when that ignored local file is absent. Set `SOL_SYSTEM_VIEWER_DE440S_PATH` only when the kernel lives at another local path.

Calling the virtual environment's `python.exe` directly avoids PowerShell execution-policy problems. The same setup and run commands are wrapped by `setup-backend.bat` and `run-backend.bat`.

Useful pages:

- `http://127.0.0.1:8000/`: scientific viewer
- `http://127.0.0.1:8000/docs`: interactive API documentation
- `http://127.0.0.1:8000/api/simulation/state?at_utc=2025-01-01T00%3A00%3A00Z`: example time-selected state
- `http://127.0.0.1:8000/api/orbits?objects=earth,moon&at_utc=2025-01-01T00%3A00%3A00Z`: provider-consistent Earth and Earth-relative Moon trajectories

Run backend tests from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

The standard-library runner remains available from `backend`:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
