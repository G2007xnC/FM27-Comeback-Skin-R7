# Edit the complete R7 skin locally

This directory provides code to open all twelve Unity bundles, edit their compiled asset data, and rebuild a complete fourteen-file skin in a new directory. Use the 14 files in the R7, R7.1, R7.2, R7.3, R7.4, R7.5 or either R7.6.2 skin. No bundle, texture, font, game catalog, extracted object or original installer is included here.

The editable data comes from Unity's serialized type trees. It includes the UI hierarchy, classes, styles, bindings, tables, textures and other objects that survived compilation. The original author's Unity Editor project, original UXML/USS source, imported design files and project settings were not available for this release. This tool cannot recreate those originals or edit game logic that resides in the game executable or an external plugin.

## Requirements

- Python 3.12, UnityPy 1.25.4 and lz4 4.4.5 were used for verification. Install the two packages in your own Python environment.
- For editing, supply a complete, accepted R7, R7.1, R7.2, R7.3, R7.4, R7.5 or either R7.6.2 directory containing `fm_Data/StreamingAssets/aa`. A copy of just the fourteen files in [assets.json](assets.json) is sufficient. Each command checks their SHA-256 hashes. Use a separate workspace for generated files and keep your installed game closed when deploying your own changes.
- A full editable checkout creates over 21,000 files. Allow about 1 GB for the first checkout and extra space for variants. A single-object export needs much less space.

## Rebuild both R7.6.2 packages

Extract the [R7.6 full manual ZIP](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/v7.6/FM27-Comeback-Skin-27.2.0-R7.6.zip) into `../../../R7.6`. Its `fm_Data` directory is the input. The repository's `../../skin` already contains standard R7.6.2. Run these commands from this directory and choose a new output directory.

```sh
python build_27_2_1.py ../../../stock-27.2.0 ../../../stock-27.2.1 ../../../R7.6 ../../../R7.6-No-PreMatch-Map ../../../new-R7.6.1
python build_r7_6_2.py ../../../new-R7.6.1 ../../../new-R7.6.2
python verify_navigation.py ../../../new-R7.6.2/r7_6
python verify_navigation.py ../../../new-R7.6.2/r7_6_no_map
python verify_r7_1.py ../../../new-R7.6.2/r7_6
python verify_r7_1.py ../../../new-R7.6.2/r7_6_no_map
```

The output contains two full manual ZIPs and their unpacked trees. The map edition keeps the three R7.5 travel templates intact. The opaque team selection background appears after the map closes or immediately in the no-map edition. Both editions clear the frame tint without placing a solid fill behind the half-time or full-time report. The club overview and Honours trophy cabinet use the game's winner-year binding. The no-map variant removes the trip overlay, its header cover and the corresponding setters. The underlying team selection and the start-match action remain in place.

The checks compare rebuilt assets and archives, verify both tooltip bindings and confirm the three-template difference. Check rendering in a running match and hover over trophies in a save with several wins to confirm the visual result.

To verify all three release packages, place the published R7.6.2 Setup-EN ZIP alongside the two rebuilt manual ZIPs. Run `python verify_release.py ../../../R7.6 ../../../new-R7.6.2`. See the [installer build guide](../rebuild/) to reproduce the executable.

## Rebuild R7.5

Start from the [R7.3 skin](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/tree/R7.3/skin). Run from this directory. Generate the private lookup file with Python 3.14 for its standard Zstandard module, then use the Python 3.12 build environment for the Unity tools.

```sh
python -m pip install -r requirements.txt
py -3.14 city_inputs.py path/to/db/2700/2700_fm cities.json --names path/to/cities.lnc --names path/to/stadiums.lnc
python build_r7_5.py build path/to/R7.3/skin path/to/new-R7.5 --cities cities.json
python verify_r7_5.py path/to/R7.3/skin path/to/new-R7.5
python verify_navigation.py path/to/new-R7.5
python verify_templates.py path/to/stock-27.2.0 path/to/new-R7.5
python verify_r7_1.py path/to/new-R7.5
python build_r7_5.py package path/to/new-R7.5 FM27-Comeback-Skin-27.2.0-R7.5.zip
python build_r7_5.py package --patch path/to/new-R7.5 FM27-Comeback-Skin-27.2.0-R7.5-Update-from-R7.4.zip
```

R7.5 builds straight from R7.3 and reuses the R7.4 city index. Use the same database and localization inputs listed below. The six-file update applies to R7.3 and R7.4.

Use [the R7.5 verifier](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/tree/R7.5/source/skin-build) to check the three historical ZIPs. The template comparison reads the original game files and checks nested control references. These checks run offline.

## Rebuild R7.4

Start from the [R7.3 skin](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/tree/R7.3/skin). Run from this directory. Generate the private lookup file with Python 3.14 for its standard Zstandard module, then use the Python 3.12 build environment for the Unity tools.

```sh
python -m pip install -r requirements.txt
py -3.14 city_inputs.py path/to/db/2700/2700_fm cities.json --names path/to/cities.lnc --names path/to/stadiums.lnc
python build_r7_4.py build path/to/R7.3/skin path/to/new-R7.4 --cities cities.json
python verify_r7_4.py path/to/R7.3/skin path/to/new-R7.4
python verify_r7_1.py path/to/new-R7.4
python build_r7_4.py package path/to/new-R7.4 FM27-Comeback-Skin-27.2.0-R7.4.zip
python build_r7_4.py package --patch path/to/new-R7.4 FM27-Comeback-Skin-27.2.0-R7.4-Update-from-R7.3.zip
```

The database inputs are FM 2700 `client_db.dat` and `lang_db.dat`. The release used two additional localization files credited to Chowsonpower. Identify them by SHA-256 regardless of filename.

| Input | SHA-256 |
| --- | --- |
| City LNC | `44781b49006604407d5b6b256c32d2d0dc657682a31c30bdae0d76525aff9b47` |
| Stadium LNC | `5325ee5fd4092ba67c006c3ef172f8abd90eec887004030816f68552f090e2f1` |
| Generated cities.json | `dfeac94da5b6750b2a22150c0408686d28c9612f25d56efb3b69276b873c4346` |

Use `--custom` on the build command for a local build with different or omitted name files. That option keeps the R7.3 input and catalog checks and skips the exact R7.4 output hashes. The package command only accepts the published skin. Keep databases, LNCs and the generated data file outside the repository.

### What the patch changes

- The R7.2 live-match width fix cleared an eight-property rule shared with pre-match views. R7.4 compensates for the reserved 210-unit inset only in the scaled pre-match layer. It leaves the live match bundle and the original rule untouched.
- Both game routes use `RevampTacticalPlanner`. The tactics fallback now supplies the native pre-match variables during the Tactics and SubmitTeam flow states. Navigation hides the side panel only on the corresponding tactics tab. Ordinary tactics uses the original branch. The fallback retains its host title bar. It does not trigger another screen transition or submit a lineup.
- The extractor joins stadium references, city UIDs, nations, language tables and name overrides. It projects the database coordinates and reuses existing rules within the rounding tolerance. The game binds city names to CSS classes at runtime. Separate venue-name bindings disambiguate same-name cities only for unique city and stadium pairs. Club nation still supplies the country hint. Neutral venues, modified data or repeated names can remain ambiguous.
- All 16,009 legacy map points are retained. The build adds 12,740 projected points, including coverage beyond the original index. The input tool reports the 19 venue cities with zero coordinates separately. No geographic position is inferred from a translation or a zero pair.

### Offline results

We evaluated the compiled selectors for each of the 52,388 stadiums with usable coordinates, with club and stadium in the same nation. In each language we used its own city and stadium names and compared the selected point to the projection of the city's database coordinates. The Chinese override test used the two files above and Simplified Chinese for remaining entries.

| Input | Correct | Wrong point | No match |
| --- | ---: | ---: | ---: |
| R7.3 with Chinese overrides | 33,159 | 827 | 18,402 |
| R7.4 with Chinese overrides | 52,381 | 3 | 4 |
| R7.4 across 25 built-in languages | 1,309,668 | 26 | 6 |

The last row counts stadium and language combinations. No previously correct stadium in these comparisons became a miss or moved to an incorrect point. Identical city and venue names can still refer to separate coordinates. Home and away selectors agreed in the simulation.

The checks compare serialized objects, binding arguments, style declarations, pre-match selector scope and all unaffected bundles. They do not run the game. In FM, check both sides of a fixture, return to team selection, open tactics outside match day and check the live, half-time and full-time layouts.

## Rebuild R7.3

Use the published R7.2 skin as input. The full ZIP contains 14 files. The optional patch contains the four files needed to upgrade R7.2.

```sh
python build_r7_3.py build path/to/R7.2/skin path/to/new-R7.3
python build_r7_3.py package path/to/new-R7.3 FM27-Comeback-Skin-27.2.0-R7.3.zip
python build_r7_3.py package --patch path/to/new-R7.3 FM27-Comeback-Skin-27.2.0-R7.3-Update-from-R7.2.zip
```

## Rebuild R7.2

Use the [published R7.1 skin](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/tree/R7.1/skin) as input. Run from this directory. Each build verifies the input and all fourteen output hashes. The patch archive includes only the three files that differ from R7.1.

```sh
python -m pip install -r requirements.txt
python build_r7_2.py path/to/R7.1/skin path/to/new-R7.2
python package_r7_2.py path/to/new-R7.2 FM27-Comeback-Skin-27.2.0-R7.2.zip
python build_r7_2.py --header-only path/to/R7.1/skin path/to/header-only
python package_r7_2.py --header-only path/to/header-only FM27-Comeback-Skin-27.2.0-R7.2-Player-Header-Patch.zip
```

## Rebuild R7.1

Use the original [R7 skin](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/tree/R7/skin) as input. Run from this directory and choose a new output path.

```sh
python -m pip install -r requirements.txt
python build_r7_1.py path/to/R7/skin path/to/new-R7.1
python verify_r7_1.py path/to/new-R7.1
```

The build checks all 14 output hashes against [assets.json](assets.json). To package the release from a checkout of the R7.1 tag, run `python package_r7_1.py FM27-Comeback-Skin-27.2.0-R7.1.zip`. The examples below accept the original R7 skin or R7.1.

## Export and change an object

Run these commands from this directory. The examples use placeholder paths.

```text
python skin_editor.py list R7 --name ClubInfoReportBlock
python skin_editor.py export R7 MY_STADIUM_EDIT --bundle ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle --id 756759369436687353
python skin_editor.py build R7 MY_STADIUM_EDIT MY_NEW_SKIN
```

Between the second and third commands, edit the JSON under `MY_STADIUM_EDIT/objects/`. The local `checkout.json` records the asset name, path ID, type and original hashes. Keep that index intact. The output directory contains the complete fourteen-file skin, including its updated addressable catalog. The tool never overwrites the supplied R7 directory.

To work on the **whole skin**, omit the filters.

```text
python skin_editor.py export R7 MY_FULL_CHECKOUT
python skin_editor.py build R7 MY_FULL_CHECKOUT MY_NEW_SKIN
```

This exports all 21,984 serialized objects and the two streamed data members that travel alongside serialized objects. Use `--format raw` to export original object bytes instead of JSON. A complete bundle or full checkout includes applicable `.resS` streams under `streams/`. A single-object export omits those streams. The embedded binary fields in a JSON tree use a tagged base64 representation. A full export of the accepted release returned a readable type tree for every object.

Builds preserve untouched bundles verbatim. For each changed bundle, the builder checks that all path IDs are intact, every unchanged serialized object retained its exact bytes, changed JSON trees round-trip, and streamed data has the expected hashes. It updates the bundle CRC, size and catalog hash. Stream replacements must preserve length. Changing object IDs, adding new objects, resizing streamed data or rewriting the asset dependency graph is outside the editor's scope. Schema-valid changes can still break the game UI. Verify your own builds in a disposable profile before distribution.

## Rebuild from an earlier compiled skin

`pipeline.py` implements the R4-to-R5 report styling changes and R5-to-R7 stadium edit. It accepts a verified R4 or R5 asset snapshot and creates a new directory. It refuses unknown input hashes and checks every intermediate and final asset against [assets.json](assets.json).

```text
python pipeline.py R4 NEW_R7 --from r4 --to r7
python pipeline.py R4 NEW_R5 --from r4 --to r5
python pipeline.py R5 NEW_R7 --from r5 --to r7
```

R7 intentionally uses the R5 inbox template. R6's separate inbox experiment is outside this path. This pipeline does not build the original 1.9.6 skin from an empty Unity project or reconstruct R4 solely from the stock game and legacy skin.

## What matches the original inputs

[object-provenance.json](object-provenance.json) records an independent comparison of the 21,984 R7 objects against the compiled 27.2.0 stock game and the original 1.9.6 skin for 27.1.1. A match required the same bundle, path ID, Unity type and raw SHA-256. The report includes counts and identifiers/hashes for objects matching neither source. No object content is included.

| R7 object's bytes | Count |
| --- | ---: |
| Match both inputs | 15,592 |
| Match stock 27.2.0 only | 4,950 |
| Match the legacy skin only | 1,057 |
| Match neither at the same path ID | 385 |

The counts describe serialized bytes. They do not establish ownership or the number of edits made by a person. The [historical repair tools](../history/README.md) cover the R3 footer stylesheet and the complete R3-to-R4 asset change. No verified complete build from only the original 27.1.1 skin and the stock 27.2.0 game to R3 is available. The 385 unmatched objects are available in editable form by exporting a user-supplied accepted R7 bundle.

To repeat the comparison, supply your own clean stock tree, original flat twelve-bundle skin directory and R7 tree. The script validates input hashes first.

```text
python compare_sources.py STOCK_27_2_0 LEGACY_1_9_6_SKIN R7 MY_COMPARISON.json
```

## What was tested

- A separate build starting from the fourteen verified R4 files reproduced all fourteen R5 hashes and then all fourteen R7 hashes.
- A full export produced 21,984 editable JSON objects, with no raw-only fallback. A no-edit build reproduced the exact fourteen R7 files. The two streamed members are each 143,376 bytes.
- An actual edit to the stadium object's class list rebuilt the gameworld bundle, its catalog and hash. The modified object's raw bytes and decoded tree matched the historical R5 stadium object. All other 10,289 objects in that bundle retained their original bytes.
- A fixed-size test edit to a streamed member rebuilt its bundle and catalog and preserved all serialized objects. These were offline file tests. No game or installer was started.
