# Stadium asset change

For an editable checkout of the entire released skin, see [the whole-skin editing tools](../skin-build/README.md). This directory documents the smaller R5-to-R7 stadium change.

`build_r7.py` contains the R5-to-R7 stadium edit and the addressable catalog update. It accepts an existing copy of the 14 matching R5 resources. R5 inputs are not included here. See [the asset manifest](../../manifests/assets.json) for the expected input and output hashes.

The target is `ClubInfoReportBlock`, path ID `756759369436687353`, in the gameworld visual tree preload bundle. The guarded edit selects the unique stadium tile in the `fmet-c24-right` column. Its R5 class list is `["width-50-percent", "fmet-c24-stadium"]`. Its R7 class list is `["fmet-c24-stadium"]`. This preserves both children and all picture and text bindings. The catalog binary receives the new bundle CRC and size, and its hash is regenerated.

Only this object differed among the 10,290 serialized objects in the R5 gameworld visual tree bundle. R5 and R7 have the same raw `PortalMessagesTabContent` SHA-256, `11dfe5d331b10d4aafbec7571141ba3b547bcce3f4d0433c9a8aa666cafa798b`. Eleven of the 14 R5 files are already the released R7 bytes.

## Rebuild the asset snapshot

Use Python 3.9 or later with UnityPy 1.25.4 and lz4 4.4.5. Supply a verified R5 directory that contains `fm_Data` and choose a new output directory in an existing parent.

```text
python build_r7.py PATH_TO_R5 NEW_OUTPUT_DIRECTORY
```

The script checks all 14 input hashes, changes the stadium tree, updates the catalog and checks every output against the frozen R7 hash before moving the result to the requested directory. A mismatch aborts. A separate run using Python 3.12, UnityPy 1.25.4 and lz4 4.4.5 reproduced the accepted SHA-256 values for all 14 files. Rebuilding the asset snapshot is separate from rebuilding the installer or recreating the original skin.
