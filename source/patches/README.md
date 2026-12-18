# Optional patches

The installer builds both helpers separately from the original mods. FMLife requires FM27PersonalLife 0.9.0. Its navigation and sidebar improvements come from FM27 Smooth UI 1.2. The standalone plugin takes precedence when installed. The scoreboard option uses a merged match bundle with three Megapack objects. It also uses a club-name index derived from the FM database and name files. The original plugins and BroadcastAssets are supplied by the user.

## Rebuild the nine optional resources

Use a working copy of this directory. The game folder must contain the matching BepInEx 6 IL2CPP references and FM27PersonalLife assembly. Use the same 27.2.1 club database and name overrides for a byte-identical name index. From the repository root, run the following in PowerShell 7 with the Roslyn assemblies available. Use Python 3.14 for the name index and the [skin build environment](../skin-build/) for the merge.

```powershell
py -3.14 source/patches/score/build_names.py ../game
py -3.12 source/patches/merge.py ../stock ./skin ../no-map ../megapack ../compiled-patches
./source/patches/Build-Patches.ps1 -Game ../game -PayloadDirectory ../compiled-patches/payload
```

Use a new output directory. Supply the folder containing FMScoreboards.dll, FMBroadcast.dll and BroadcastAssets as the Megapack directory. If the original match bundle is elsewhere, append its file path to the merge command. Pass the resulting payload directory to [rebuild_payloads.py](../rebuild/) with `--patches`. If your database or compiler differs, the installer resource export in that guide preserves the release bytes.
