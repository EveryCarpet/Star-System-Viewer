# Contributing to Star System Viewer

SSV is an Apache-2.0 civilian visualization project, not mission-navigation
software. Third-party code, imagery and scientific data retain their own terms;
read LICENSING.md and THIRD_PARTY_NOTICES.md before redistributing them.

## Run and validate

From the repository root in a normal terminal, not Python IDLE:

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -e "./backend[test]"
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
```

On Linux/macOS use backend/.venv/bin/python instead. Tests that require the optional
local DE440s kernel or Windows runtime report skips when those inputs are absent;
the tests do not download them. The backend pytest configuration explicitly adds
backend to its import path, so it does not depend on this maintainer's editable install.

For the primary Windows desktop viewer, follow docs/desktop-prototype.md. The
separate React development frontend uses the existing pnpm lockfile:

```powershell
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend run test
pnpm --dir frontend run build
$tests = @(Get-ChildItem scripts -Filter '*.test.mjs' |
  Where-Object { (Get-Content $_.FullName -Raw).Contains('node:test') } |
  ForEach-Object FullName)
node --test @tests
```

Node must support the React tests' --experimental-strip-types flag. Use the
recorded package lock; do not add a second npm lockfile or suppress build warnings.
Dependency installation may use the internet. Ordinary test runs and local
approximate planetary calculations do not require live astronomy queries.

## Boundaries

- Keep external-source logic in backend provider adapters. Preserve persistent
  caches, cooldowns, source epochs and stop-on-error policy. Never query per frame.
- Preserve UTC/TDB distinctions, named frames, units, physical centers versus
  barycenters, and the distinction between current calculations and fixed references.
- Keep scientific data separate from renderer transforms. Do not rewrite the
  working Moon/camera pipeline without measured evidence and regression checks.
- Never commit kernels, databases, private profiles, saved-place backups, credentials,
  dependency directories, raw imagery, build outputs or pilot-data.
- Keep original source notices and record actual provenance. Do not invent names,
  positions, retrieval dates, review results or translation sign-offs.
- Prefer one bounded change with tests and a short explanation of user impact.

## Reports and privacy

A useful bug report contains the SSV version, OS, reproduction steps, expected and
actual behavior, and a reviewed screenshot. Do not post your profile directory,
database, private notes, personal backup JSON or credentials. The app's local
report exporter does not send anything automatically.

No public issue URL or private security inbox has been configured yet. For a
suspected vulnerability, do not put exploit details or secrets into a public issue.
The repository owner must enable a private reporting channel before advertising
one; do not assume an unconfigured address is monitored.

## Release preparation

See docs/release/github-readiness.md. Source snapshots use an explicit file list,
not git add . from the parent repository. Preparing a snapshot is not permission
to push, publish a release, or distribute unreviewed data and executable dependencies.
