# PitchTracker

**Evidence-first pitch tracking for baseball and softball.** PitchTracker is a
Windows desktop app for exploring what two cameras can measure: paired video,
3D pitch trajectories when evidence permits, and the diagnostics behind each
result. It makes missing or rejected measurements visible instead of hiding
them.

[Quick start](docs/QUICK_START.md) · [Latest release](https://github.com/berginj/PitchTracker/releases/latest) ·
[Current status](docs/CURRENT_STATUS.md) · [Help test](docs/TESTING_NEEDED.md) ·
[Report a problem](SUPPORT.md) · [Apache-2.0 license](LICENSE)

## Status at a glance

- **Ready to explore:** simulator and controlled engineering tests; no cameras
  are required to try the simulator.
- **Not yet validated:** physical speed or plate-location accuracy. Software
  tests do not establish real-world measurement accuracy.
- **Latest public release:** [`v2.0.0`](https://github.com/berginj/PitchTracker/releases/tag/v2.0.0)
  has no installer asset. Run from source; the older v1.5 pilot installer is not
  the current v2 build.

See [Current Status](docs/CURRENT_STATUS.md) for software, release and hardware
evidence, and the [Roadmap](docs/ROADMAP.md) for open work.

## See the workspace

![PitchTracker Live workspace showing Latest Pitch, a synthetic camera schematic and a recent-pitch list](assets/workspace-live.png)

Actual Windows/PySide6 workspace captured offscreen with synthetic pitch data and
a schematic preview; no camera, recording or athlete data was used. The values
are illustrative, not physical measurements.

## What the app does

| Surface | What it is for |
|---|---|
| **Live** | Latest Pitch, Session Trends and Games; explicit capture/recording controls and measurement provenance. |
| **Sessions** | Replay local recordings and inspect pitch evidence and diagnostics, including unavailable or rejected results. |
| **Players** | Browse the local roster and manage active-pitcher attribution separately from historical review. |
| **Setup** | Qualify a camera pair and build saved rig/calibration evidence; physical exposure synchronization still needs independent timing evidence. |

The current development priority is local measurement research. Review mode
includes **Tools > Measurement Validation** for evidence inspection, shadow case
editing and independent comparisons. See [Desktop Measurement Research](docs/MEASUREMENT_RESEARCH.md).

## Run from source

Use Windows 10 or 11. Python 3.14 is recommended; Python 3.13 requires
Microsoft C++ Build Tools for the pinned PyYAML dependency. See
[Installation](README_INSTALL.md) for details.

```powershell
git clone https://github.com/berginj/PitchTracker.git
cd PitchTracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python launcher.py --backend sim
```

The simulator skips camera validation. For a camera-backed run after qualifying
the pair, use the same launcher with the UVC backend:

```powershell
python launcher.py --backend uvc
```

The standalone `setup_validator.py` opens physical cameras; reserve it for an
operator-initiated hardware check. See the [operator runbook](docs/OPERATOR_RUNBOOK.md)
before field use.

Most automated tests do not require cameras. Install the test dependencies first:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Setup workflow

The [guided setup](docs/GUIDED_SETUP.md) has five stages:

1. **Cameras:** select and save the pair, capture mode and controls.
2. **Image checks:** verify pairing/cadence, focus, controls, overlap and coarse alignment.
3. **Calibration:** verify a compatible saved calibration or collect ChArUco pairs.
4. **Field and regions:** mark surveyed targets and draw regions in both views.
5. **Ready:** resolve blockers and finish setup to publish the rig profile and snapshot.

Completing setup does not establish physical accuracy. The setup snapshot,
calibration artifacts, physical approval, current preflight and pitch evidence
must remain eligible. Do not describe a camera model, trajectory mode or
measurement error bound as validated unless an active physical-validation
approval covers the exact rig, software, environment, protocol and dataset.

## Hardware testing

Field testing requires a rigid mount, two matching global-shutter UVC cameras
with stable identities, a verified target capture mode and an independent
calibrated reference device for accuracy claims. Read [Testing Help Needed](docs/TESTING_NEEDED.md)
before collecting data. It explains what to record and how to separate
development from confirmation data.

## Privacy and safety

Frames, recordings, calibration files, logs, athlete information, and facility
details may be sensitive. Keep them local by default. Public reports should use
anonymized summaries, hashes and filenames—not athlete media, raw serials,
private paths, or secrets.

## Documentation map

- [Documentation index](docs/README.md)
- [Quick Start](docs/QUICK_START.md)
- [Glossary](docs/GLOSSARY.md)
- [Operator runbook](docs/OPERATOR_RUNBOOK.md)
- [Physical validation checklist](docs/PHYSICAL_VALIDATION_EXECUTION_CHECKLIST.md)
- [Architecture](docs/ARCHITECTURE_CURRENT_STATE.md)
- [Troubleshooting](docs/user/TROUBLESHOOTING.md)
- [Support](SUPPORT.md)
- [Security policy](SECURITY.md)
- [Contributing](CONTRIBUTING.md)

Historical and exploratory material is indexed in
[the documentation archive](archive/docs/ARCHIVE_INDEX.md); use Current Status
for current product claims.
