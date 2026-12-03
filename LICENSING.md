# Licensing

SSV-authored code is licensed under **Apache-2.0**. The complete, unmodified
[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) is in LICENSE.
The appendix placeholders belong to the standard license text, not to an
unfinished SSV license application. NOTICE identifies this project.

## Scope

Unless a file carries a different notice, Apache-2.0 applies to SSV-authored
application code, scripts, tests, original documentation and configuration.
It does **not** relicense third-party dependencies, copied upstream code,
scientific tables or reference responses embedded in source/tests, images,
catalogs, ephemeris kernels or other imported material. Generated output retains
the applicable input terms; converting a file does not transfer its ownership.
See THIRD_PARTY_NOTICES.md. User annotations and private backups are not
contributions or part of a software distribution merely because SSV stores them.

## Practical consequences

The license allows modification, redistribution and commercial use without
requiring downstream applications to publish their source. Redistributors must
comply with its notice, attribution and changed-file requirements. It includes
a defined contributor patent grant and termination provision, not a warranty
against all patent claims. It does not grant general rights to others' trademarks.
The license text controls; this explanation is not legal advice.

## Distribution status

Choosing this license does not approve publishing the current working tree,
Git history, bundled third-party materials or a Windows executable. A complete
dependency/asset review and project-only secret/history review remain necessary.
The source project's docs/release/distribution-boundary.json records the initial,
non-exhaustive review boundary. It is not an export allowlist or legal clearance.
No third-party permission request has been sent as part of this licensing work.

## Maintaining these files

LICENSE, NOTICE, LICENSING.md and THIRD_PARTY_NOTICES.md in the project root
are canonical. Their byte-identical copies in backend/ allow Python source
and wheel distributions to include the documents without reaching outside
the Python project. After editing a canonical document, copy it to backend/
and run the licensing tests. Do not add a fifth copy by hand for a new target.

Future Windows builds copy these documents to the executable's folder and
verify them against build inputs. React production builds emit them at the
build root. The Docker recipe copies them to /app. These four SSV documents
do not replace upstream license texts or an exact bundled-dependency inventory.
Previously built artifacts are unchanged and must be rebuilt/revalidated
before any release; this is not a retroactive claim about their contents.
