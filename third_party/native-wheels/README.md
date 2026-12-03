# Native wheel evidence

provenance.json contains small receipts, not dependency binaries or new licenses.
They identify the exact PyPI wheels whose native members and original notices
were matched to the October 30 controlled Windows candidate. Wheel archives and
original JSON responses stay ignored in pilot-data; retrieval timestamps refer to
actual downloads, not this document's edit date.

All 33 native files carried by the 11 packages match. This includes OpenBLAS,
NumPy's bundled Microsoft C++ runtime and pywebview's seven SDK/interop files.
A match through NumPy is not a direct Microsoft archive match or a new grant.
Python-runtime files and SSV's generated executable are outside this wheel set.

The original notice texts remain in the candidate's 80-file notice archive.
Do not substitute this README for them or relabel upstream components Apache.
The offline audit binds receipts to package version, exact native membership and
notice membership/hashes. Missing or changed evidence fails rather than carrying
over a review silently. A new Python ABI/platform wheel needs a fresh review even
when the package's version is unchanged.

No network call, install, DLL load or binary execution occurs during that check.
The metadata/digests were obtained over HTTPS from the listed PyPI/file URLs;
this is not a publisher-signature or build-reproducibility verification.

See ../../docs/release/windows-native-sources.md for methods and limitations.
