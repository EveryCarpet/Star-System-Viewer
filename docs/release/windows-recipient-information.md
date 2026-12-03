# Windows package information

This is an unsigned Star System Viewer candidate, not an approved public release.
No purchase, account, subscription, automatic installation or acceptance of a new
agreement occurs when these documents are generated. Final publication still
requires the owner's approval and completion of the remaining release checks.

## What changed in this package

The November 25 base application is rebuilt separately with the corrected lunar
labels and legacy stellar disclosures. This delivery step then adds
START-HERE.html and recipient-documents/. The document-packaging step does not rebuild,
patch or replace the application, native libraries, scientific assets or existing
notices. Every original file, including package-manifest.json, is preserved.
The original manifest describes the original application files. The external
delivery-manifest.json describes the complete new ZIP, including these additions.
Its executable hash must match the base candidate's executable hash.

## Python packaging summary

The base candidate incorporates official CPython 3.14.10 for Windows x64. SSV
selects modules and freezes bytecode with PyInstaller into a private application
runtime. It is not a general-purpose Python installation and omits development
tools and modules that SSV does not need. No CPython source patch or runtime-binary
modification is asserted; the build records verify the incorporated upstream
bytes and source comparisons. Dependency-specific changes/limitations remain in
DEPENDENCIES.md, including the proxy_tools metadata/notice discrepancy.

PYTHON-LICENSE.txt is a byte-identical copy of the complete original runtime
license already present in bundled-software-notices/notice-texts.zip. It includes
PSF/history/incorporated-library terms and Additional Conditions for this Windows
binary build. Keep the entire notice archive, not only this convenience copy.

## Source availability

START-HERE.html and DEPENDENCIES.md list the exact component versions and link to
their upstream sources. For MPL-covered material in this candidate:

- certifi 2026.10.19 source: https://pypi.org/project/certifi/2026.10.19/#files
- setuptools 84.0.0 source, including its vendored validation material:
  https://pypi.org/project/setuptools/84.0.0/#files

Select the source distribution for that exact version. Internet is needed to
retrieve upstream source, not to read these documents or the bundled notices.
No promise is made that a third-party site will remain available forever. A later
release with different versions needs new source pointers and notice verification.
These links are not a change of license or a claim that SSV wrote upstream code.

## Microsoft component distribution conditions

SSV-authored code is Apache-2.0. The Windows runtime components retain their own
conditions; they do not change the license of SSV's source or user annotations.
The full Python Windows notice describes conditions for redistributing its binary
build, including preservation of notices, no implied endorsement, platform scope
and protective downstream terms. It does not establish the complete applicable
terms for every independently supplied native dependency merely because its hash
matches an upstream wheel.

Before distributing a Windows binary, establish the applicable distribution
basis and downstream terms for its Microsoft runtime components. Source-code
publication alone does not satisfy or change these separate conditions.
Reading this document is not represented as assent. No acceptance dialog was
added and no terms were accepted on anyone's behalf. The public Windows release
therefore remains pending this specific decision; this is not a demand to purchase
Visual Studio, sign up for a trial, or relicense the project.

Authoritative references:
- https://github.com/python/cpython/blob/v3.14.10/PC/crtlicense.txt
- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170
- https://visualstudio.microsoft.com/license-terms/

The packaged original, version-specific texts control. This is a technical
packaging/source index, not legal advice or a newly drafted license agreement.

## Running and preserving data

Extract the entire folder before launching Star-System-Viewer.exe. Windows
10/11 x64, .NET Framework 4.6.2+ and a current Edge WebView2 Runtime are prerequisites;
Python, Node and Docker do not need to be installed separately. No prerequisite is
installed automatically and the package is not code-signed. Do not bypass Windows
security warnings. The WebView2 SDK notices do not license the separate browser
Runtime. No Microsoft/NASA/JPL endorsement is claimed.

See READ-ME.md for the existing profile location, saved-place backup/import,
optional CelesTrak cache and fixed-epoch Moon/asteroid limitations. This delivery
does not reset saved places, change the stable local origin or alter the camera,
clock, satellites, renderer or astronomy model. Separate-machine/native-dialog
testing and scientific-asset review remain separate checks.
