# Windows Download

[Download Star System Viewer for Windows x64](Star-System-Viewer-Windows-x64.zip?raw=true).

## Run

1. Download the ZIP, not GitHub's source-code ZIP.
2. Right-click the downloaded ZIP and choose Extract All.
3. Open the extracted Star-System-Viewer folder.
4. Double-click Star-System-Viewer.exe. Keep the _internal folder beside it.

Python, Node and Docker are bundled or unnecessary; do not install them to run this download.
Windows 10/11 x64, .NET Framework 4.6.2+ and Microsoft Edge WebView2 Runtime remain prerequisites.
No prerequisite is silently installed. This application is unsigned: do not disable security
protections to bypass a warning. Close another SSV instance if its local port is occupied.

Saved places remain in the separate private profile, not this program folder.
Export Saved places before upgrading. Never delete the profile to fix a port conflict.

## What Is Included

The existing tested application, Moon texture and official labels, 18 asteroid references,
and the optional guarded CelesTrak satellite sample. No personal cache, saved places,
credentials, raw datasets, ephemeris kernel, or development environment is included.

Planet positions use the existing approximate model. The bundled Moon and asteroid
references are fixed-epoch, not current ephemerides. Satellite source requests are
optional, cached and rate-limited. No live telemetry or mission-navigation accuracy is claimed.

## Integrity and Status

The download is an unsigned test candidate, not a claim of public redistribution
clearance. Publishing the repository does not resolve separate third-party distribution conditions.
The existing Microsoft-runtime distribution review remains open for a public Windows release;
all original upstream notices and conditions remain inside the ZIP.

The application executable, libraries, imagery, labels and notices are unchanged from the
tested candidate. Only one recipient document was privacy-scrubbed; ZIP timestamps
were normalized. All 163 archive entries were verified and the ZIP passed its CRC check.

Compare the checksum in [SHA256SUMS.txt](SHA256SUMS.txt):

~~~powershell
Get-FileHash .\Star-System-Viewer-Windows-x64.zip -Algorithm SHA256
~~~

This ZIP is stored here because the available repository integration supports Git file
uploads but not Release assets. Future versioned binaries should use GitHub Releases
rather than accumulate in Git history.
