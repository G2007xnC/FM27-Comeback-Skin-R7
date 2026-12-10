# Reproduce the R3 menu-footer and R4 player-profile fixes

This directory contains the English Python source for two historical repairs. The R3 operation rebuilds one stylesheet. The R4 operation rebuilds all 14 installation files. No Unity objects, compiled bundles, stock catalog, third-party mappings or images are distributed in this directory.

| Operation | Input | Verified output |
|---|---|---|
| `r3-footer` | R2 default stylesheet | Exact R3 stylesheet. Five rules scoped to the intro panel give the footer title, action button and text room to fit. |
| `r4` | All 14 R3 files and the original Windows Comeback Skin v1.9.6 `skin/` directory | Exact R4 install tree. The missing career-statistics row and its inline stylesheet are read from the supplied v1.9.6 bundle. Their manifest entries and catalog registrations are restored. |
| `recover-r3` | All 14 R4 files | Exact R3 install tree. This makes the forward repair testable if you own R4 but no longer have an R3 copy. |
| `recover-r2-style` | Original R3 or R4 default stylesheet | Exact R2 default stylesheet. This recovers only that file. |

## Run locally

Install the pinned dependencies from [the skin build](../skin-build/requirements.txt) into your Python environment. The commands below run from the repository root. Replace the sample paths with paths to your own files. Install trees start with `fm_Data/`. The upstream `skin/` directory contains the original bundle filenames directly. Each output path must be unused and its parent must exist.

```text
python -m pip install -r source/skin-build/requirements.txt
python source/history/history.py recover-r3 ../private/r4 ../private/r3
python source/history/history.py r4 ../private/r3 ../private/original-1.9.6/skin ../private/rebuilt-r4
python source/history/history.py recover-r2-style ../private/r4/fm_Data/StreamingAssets/aa/StandaloneWindows64/ui-styles_assets_default.bundle ../private/r2-style.bundle
python source/history/history.py r3-footer ../private/r2-style.bundle ../private/r3-style.bundle
```

Each operation checks its required input and output SHA-256 values. The R3 file hashes come from the R4 installer upgrade table. Eleven equal the corresponding R4 hashes and three differ. Use [the R4 to R7 pipeline](../skin-build/pipeline.py) to continue with the recovered R4 tree.

## What was tested

```text
python source/history/test_history.py
python source/history/test_history.py --r4 ../private/r4 --original-skin ../private/original-1.9.6/skin
```

The first command checks the menu selector scope and both catalog registrations using synthetic data. The second runs those tests and compares real, user-supplied assets in a temporary directory. Validation on Windows with UnityPy 1.25.4 and lz4 4.4.5 reproduced the following results.

* Removing R4's row registrations, row and inline stylesheet recovered all 14 recorded R3 digests. The starting reference was a retained R4 tree. No archived R3 release ZIP was used in this verification.
* The R3-to-R4 build matched the retained R4 reference byte for byte across all 14 files. Both recovered donor objects matched the original 1.9.6 bundle. Every existing R3 object in that bundle other than the manifest remained unchanged.
* Reversing the five rules and the one added dimension recovered the R2 stylesheet with SHA-256 `e74bfc4348f33853f7fe554f6e1f0c44e4590e45e6f5b983bbb4addf36304e4b`. Applying the rules produced the R3 stylesheet with SHA-256 `eeaa5608eac2a014c11c55c12aa6aea283a0fa0838fee193d6a033556728c88c`.

The historical R2 and R3 upgrade records also identify different gameworld-bundle hashes. The menu patch alone cannot account for that change or reproduce the complete R2-to-R3 release. These scripts do not reconstruct the earlier port to game version 27.2.0 or claim to expose the upstream author's source project. They operate on private copies and never run the game or either installer.
