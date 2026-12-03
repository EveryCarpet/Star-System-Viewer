# Clean Windows test: local, not outsourced

November 19 update: use the [current family acceptance kit](desktop-family-acceptance.md)
for the November 18 Windows ZIP. The staging script now pins that already-tested
artifact and checks its 28-body reference contract. The October instructions and
results below are historical; do not mix old kit files with the current candidate.
Second-computer certification and native file-dialog testing remain open.

Prepared October 25, 2026. **A test kit is not evidence of a clean-machine pass.**
October 26 follow-up: [automated acceptance results and firmware-only VM
probe](desktop-acceptance-2026-10-26.md). No Windows guest is installed yet.
The exact unsigned October 12 candidate remains unchanged. Host-specific
installation details are intentionally omitted from this source snapshot.

## Host preflight

A Linux container cannot validate this Windows GUI executable on a fresh
Windows installation. Use a separate test machine or a properly licensed VM.
Do not change BIOS or disable Memory Integrity/VBS as a testing shortcut.
Check hypervisor coexistence before installing or starting a test VM.
Installation success alone is not evidence of Windows guest compatibility.

Planning estimates, not measured resource consumption: 8 GB guest RAM, four
virtual CPUs, a dynamically allocated 80 GB virtual disk, roughly 30-80 GB
eventual disk use and several GB of installation downloads. Allow 1-2 hours
for setup/reboots and testing, longer if installation or acceleration fails.
No paid account or hosting is needed for this local plan. Evaluation eligibility
and terms must be satisfied; the existing host license is not assumed to cover
another Windows installation.

Microsoft's evaluation page currently requires registration and describes a
90-day evaluation. Any required account sign-in, personal registration or license
acceptance is for the owner to complete, not something to fabricate or bypass.
Never install the evaluation over the host operating system.

Primary sources checked October 25:
- [Windows Sandbox editions](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)
- [Windows evaluation prerequisites](https://www.microsoft.com/en-us/evalcenter/evaluate-windows-11-enterprise)
- [VirtualBox base package and optional Extension Pack](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Introduction.html)
- [VirtualBox Hyper-V coexistence caveats](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/EN-VBOX-7-2-USER.pdf)

## Prepared kit

From the SSV project root:

    .\backend\.venv\Scripts\python.exe scripts/prepare-clean-windows-test.py --output pilot-data/clean-windows/my-new-kit

The output is a NEW ignored directory containing only the validated application
ZIP, its expected checksum, this guide and Run-Acceptance.ps1. No owner database,
private browser/desktop profile, source tree, credentials, Windows ISO or VM
software is copied. Modified candidates and unsafe archive paths are rejected.

Candidate ZIP SHA-256:
bccab846720b713bdc8e5005a62d4eecb52159aea7833081bf59bb53a3a8be48

## Inside an actual clean guest

First record the Windows ISO source/hash, version, evaluation/license basis,
VM manager version/settings and whether WebView2 was already present.
Install no Python, Node, Docker or development tools inside the guest.
Do not bypass Windows signing/antimalware warnings; record them for review.
The current candidate is unsigned.

Use a read-only transfer of only the kit, not a whole host drive or project.
Disable shared clipboard, drag-and-drop, USB and unrelated host folder sharing.
Install/activate Windows and any approved Microsoft WebView2 prerequisite
deliberately, then disconnect the VM network before SSV's offline acceptance run.
Snapshot this clean baseline before running the candidate.

From the kit directory in the guest's normal PowerShell, using the normal
execution policy:

    .\Run-Acceptance.ps1 -OutputDirectory C:\SSV-Acceptance\run-01
    .\Run-Acceptance.ps1 -OutputDirectory C:\SSV-Acceptance\run-01 -Reopen

The runner is intended for built-in Windows PowerShell 5.1/.NET, not a separately
installed development runtime. Actual 5.1 execution remains unverified here:
the host's existing policy rejected unsigned script files, and was not changed.
If the guest policy also blocks the runner, record the block and obtain an
approved testing/signing path rather than bypassing its policy.
First launch requires a NEW folder; reopen retains its
private profile and refuses to overwrite previous evidence.
Ports 8766/9335 must be free. The test-only CDP listener is loopback and exists
only while the isolated app is running. The ordinary launcher enables no CDP.

Automated checks cover artifact integrity, nine initial display states,
health/readiness, disabled refresh/analytics, pause/resume, synthetic private
bookmark/pin storage, backup round trip and restart persistence. Screenshots and
JSON results remain local. A synthetic lunar annotation does not invent a Moon
ephemeris; without an imported cache, no Moon body is rendered in this fresh scene.

The runner always leaves clean-machine certification false. An operator must
review the environment evidence and manual checks instead of mistaking a running
hypervisor, or a successful script on a development PC, for a clean guest.

## Manual gates

Record actual results, not assumptions:

1. Normal executable launch and readable window on the clean guest.
2. If WebView2 is absent: clear prerequisite message, no silent old-engine fallback.
3. Real native Export/Save dialog saves a backup and cancel does not lose records.
4. Real native Import/Open dialog restores a backup into a separate test profile;
   cancelling or supplying invalid JSON preserves existing records.
5. Close/reopen; exact private coordinates remain. Replace the program directory,
   retain the profile and confirm saved data again.
6. Compare screenshots, source badges and clock behavior. Do not use VM frame
   timing as a physical-GPU performance promise.
7. No user elevation, new provider downloads or personal accounts required by SSV.
8. All test app/backend processes stop after closure. Preserve results before
   reverting or discarding the VM.

For a HOST rehearsal of this runner only, use a new project-local output folder
and add -HostRehearsal on BOTH calls. Such results are explicitly marked
host_rehearsal_not_clean_guest, not a clean-machine test.

## October 25 kit results

- Six new kit tests passed: exact-file staging, changed-artifact rejection,
  refusal to overwrite, path confinement and unsafe archive member rejection.
- All 716 Python tests passed in 37.63 seconds; pip check found no broken requirements.
- The actual executable passed first launch and full restart via the runner on
  the existing PowerShell 7.6.5 host. Screenshots were inspected.
- Health/readiness, nine initial display states, disabled refresh/analytics,
  pause/resume, JSON backup and exact private-record persistence passed.
- Test processes exited 0 and both test listeners closed.
- Windows PowerShell 5.1.26100.9711 rejected the unsigned script under its
  unchanged policy. No 5.1 execution success or clean-guest result is claimed.
- The original cache and candidate ZIP checksums remain unchanged. No SSV
  runtime code, renderer, dependency or binary was modified in this slice.
- Native OS file dialogs and the genuinely clean guest are still untested.

Host-only evidence is in pilot-data/clean-windows/host-rehearsal-b; it includes
the actual shell version and clean_machine_certified=false. The kit is ignored
local test material, not a published artifact. JavaScript/React build checks were
not rerun in this test-tool-only slice; their October 12 results are historical.

## Virtual-machine testing scope

The historical firmware-only probe did not certify a Windows guest. Detailed
host inventory and installation records are private and are not release inputs.
Use appropriately licensed Windows media and keep test profiles isolated.
An Enterprise evaluation is optional, not an SSV prerequisite or a recommendation
to replace a working operating system.
