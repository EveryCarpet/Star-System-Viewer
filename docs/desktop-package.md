# Star System Viewer - Windows release candidate

This folder is a LOCAL, UNSIGNED prototype, not an approved public release.
Keep the entire Star-System-Viewer folder together and extract it before use.
Double-click Star-System-Viewer.exe. Python, Node and Docker are not required on
the target machine. Supported Windows, .NET Framework 4.6.2+ and a current Edge
WebView2 Runtime are still prerequisites. No runtime is installed automatically.

The executable contains the same existing backend viewer and local approximate
planetary model. It does not make the astronomy more accurate. Moon imagery and
official label assets are bundled with source credits and the documented NASA/USGS
reuse basis. That does not approve the complete Windows distribution. No owner cache or private
annotations are included. The initial scene has the Sun and eight planetary
display states, 18 named asteroid references, and a clearly labeled fixed-epoch Moon reference for surface
exploration. The Moon reference is not its current location or lunar phase.
Its display follows the Earth marker using a fixed same-epoch physical
Earth-to-Moon offset; the scientific vectors and old epoch remain unchanged.
Current lunar phase, transit estimates and motion arrows are not offered for
this reference. Its reference epoch is not a successful remote sync.
An imported science cache takes precedence. Other supplemental positions
still require a separately imported cache. If the reference is missing or
corrupt, the nine-body planetary view remains usable; re-extract the complete
program folder to restore it. No kernel or personal database is bundled.
Earth retains the documented Earth-Moon-barycenter compatibility limitation.
General JPL refresh, the legacy TLE overlay and usage analytics remain disabled.

## Satellites and asteroids

The named asteroid references include Ceres, Pallas, Juno, Vesta, Hygiea,
Psyche, Lutetia, Ida, Mathilde, Davida, Interamnia, Gaspra, Itokawa, Didymos,
Apophis, Bennu, Ryugu and Eros. Search a name, then choose the result to center
and zoom. Their August 3, 2026 vectors are explicitly NOT current positions;
the clock does not propagate them. The faint belt dots are a density guide,
not additional detected objects. Source epochs and original scientific vectors
remain inspectable; reference objects are excluded from current transit estimates.

To see artificial satellites, check the CelesTrak satellite sample in the left
panel. This is the one optional online data layer in this candidate. First use
may take several seconds. It loads up to 144 public objects across stations,
visual, weather, GPS, GEO and science, including ISS when public elements are
usable. Once loaded, search ISS or another loaded name and choose the result.
Orbit tracks can be toggled separately. Source epoch, ingestion time, TEME frame
and SGP4 provenance are shown in details. Nationality remains unknown without
a locally cached SATCAT ownership record; no country is guessed.

Only compressed CSV/OMM requests are used, not legacy five-digit TLE queries.
Each group is cached in the local profile for at least two hours; different GP
downloads are paced by two seconds. Any non-200, invalid source or network
failure stops further source requests for review, retaining existing good data.
Do not repeatedly restart or reset caches to bypass this protection.
Locally cached elements may remain usable offline, but positions farther than
seven days from the source epoch are not displayed. No absent position is invented.
Propagation occurs when the layer loads, at the displayed propagation epoch,
independently of the planetary simulation clock. Reopen and enable the layer
to reevaluate; this is not a live telemetry feed. Satellite data is not bundled.

Internet failure must not prevent planet, Moon, asteroid-reference or saved-place
use. Multiple devices behind one public IP still share the upstream's limits;
each device's cache cannot coordinate with other devices or unrelated software.
If a source stops requests, inspect the diagnostic rather than retrying repeatedly.

## Private data and upgrades

Packaged builds default to %LOCALAPPDATA%\StarSystemViewer\profile with the stable
origin http://127.0.0.1:8765. Closing the window stops its backend.
Do not delete the profile or change ports to work around a conflict. Close another
SSV desktop instance first. An ordinary browser server on 8000/8001 can stay open.
Port 8766 is used by developer rehearsals; normal double-click launch uses 8765.
An occupied-port error is an intentional safety stop, not lost saved data.
Do not delete the profile or change its port. Close the other SSV window first.
To upgrade, close the app, extract a new program folder and reopen it. The profile
is independent of the executable location. Back up your Saved places JSON first.

The source-mode prototype uses pilot-data/desktop in its project instead.
Migration is deliberate, never automatic: export Saved places JSON in the old
viewer, close it, and import that JSON in the new app. Existing browser profiles
are also separate. Do not copy a running WebView2 profile.

For a verified read-only science-cache copy into a NEW destination only:

    .\Star-System-Viewer.exe --import-cache "C:\path\to\your\ssv.sqlite3"

An existing destination is never overwritten. This does not transfer saved places.
After first use, omit --import-cache. For testing a dedicated local profile:

    .\Star-System-Viewer.exe --profile "C:\local-test\SSV-profile" --port 8766

Keep the same profile/port pair on subsequent runs. OneDrive paths are refused.
The developer's rehearsal explicitly overrides the profile to stay inside the
project; it does not write into the real default LocalAppData profile.

## Build and verification

The November 25 candidate rebuild includes corrected UTF-8 official lunar text,
truthful disclosures for six legacy stellar illustrations (when present in an
imported science cache), and the same positions/rendering behavior. Those stellar
records have unknown original measurement/retrieval epochs; the system marker is
not a physical star and Proxima planet offsets are not measured orbital locations.
See START-HERE.html for the separate-laptop checklist. Its real Save/Open dialogs,
hardware behavior and owner publication approval remain separate from host tests.
The owner has not established a Microsoft-runtime redistribution basis; this
package must not be described as cleared for public release.

Latest first-run work: [offline Moon reference](release/desktop-first-run-reference.md).
The [isolated upstream Python release build](release/windows-release-runtime.md),
November 17, uses its own project-local Python 3.14.10 environment, not the
owner's working backend/.venv. The exact artifact and checksums are documented
there. It remains a local unsigned candidate, not a public release.

The controlled candidate built October 30 and validated November 10 is documented
in [the controlled-build report](release/windows-controlled-build.md). The previous
October 12 candidate is preserved; do not replace its files manually.

From the source-project root, in PowerShell:

    .\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-desktop-build.txt
    .\backend\.venv\Scripts\python.exe scripts/build-desktop.py --output pilot-data/desktop-builds/my-new-build

Choose a NEW output directory each time. The build refuses overwrite and confines
its outputs to pilot-data/desktop-builds. It includes only the validated literal
runtime asset graph, uses pinned PyInstaller tools, excludes raw data and private
state, and writes per-file hashes plus a ZIP checksum. The executable is one
folder, not one self-extracting file. Keep _internal with the executable.

The builder now uses isolated Python and an explicit native-library search PATH,
with build-local temporary files and PyInstaller cache. It does not inherit
unrelated developer-tool directories. After collection, unknown native source
provenance blocks ZIP creation instead of deleting DLLs from an existing package.
The build-policy.json and native-source-policy.json receipts describe this check;
a passed source check is not redistribution clearance or a reproducible-build claim.

If the selected Python runtime requires its known TLS policy PEM file, the builder
preserves the exact public certificate bytes and trust/reject labels. It rejects
private keys or malformed input and verifies the packaged hash. It never disables
TLS verification. Unmodified Python does not need this runtime-specific file.
That input and the current development runtime remain subject to release review.

The build-environment-notices directory records original installed-package
notices, not an exact bundled SBOM or legal clearance. Review native DLLs and
Microsoft prerequisites separately. SSV-authored code is Apache-2.0.
Controlled builds also write bundled-software-notices with actual embedded-module
membership, dependency-source comparisons, file hashes and selected notices.
Mismatched module membership, installed dependency source/version, reviewed SDK
bytes or native-file membership abort the build. Other native hashes identify
the bundled bytes, not authenticated upstream content. Pending native licensing
is reported as needs_review, not permission to publish. Verified original
proxy_tools and WebView2 SDK notices are included without altering installed
dependencies. See docs/release/windows-notice-audit.md in the source project.
Controlled builds carry LICENSE, NOTICE, LICENSING.md and THIRD_PARTY_NOTICES.md
beside the executable and verify them against source. This is not a complete
third-party notice bundle or asset redistribution clearance. The previously
tested October 12 ZIP is unchanged and predates these licensing additions.

Validation results and outstanding clean-machine/native-dialog checks are recorded
in the source project's docs/desktop-package-validation.md. A local executable
running with Python removed from PATH is useful evidence, not equivalent to a
fresh Windows installation. Do not claim clean-machine or signed-installer support
until those checks actually pass.

Packaging references:
- https://pyinstaller.org/en/stable/runtime-information.html
- https://pywebview.flowrl.com/guide/freezing.html
- https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution
