# Install R7 without running the installer

This route installs the full skin for **Football Manager 27, Windows Steam, version 27.2.0**. It needs no installer, plugin or script.

1. Close Football Manager. In Steam, right-click the game and choose **Manage → Browse local files**. Leave that folder open. It contains `fm.exe` and an existing `fm_Data` folder.
2. Download [R7 as a source ZIP](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/archive/refs/tags/R7.zip) and extract it. This download contains the complete `skin/` directory and no installer executable. Open the extracted repository folder, then `skin/fm_Data/StreamingAssets/aa/`.
3. Back up the **14 matching files** from the game's existing `fm_Data/StreamingAssets/aa/` folder to a separate location outside the game. Keep their relative paths. They are `catalog.bin`, `catalog.hash`, and the 12 identically named `.bundle` files under `StandaloneWindows64/`. The [file list](manifests/assets.json) gives all 14 names. If you have another skin installed, restore a matching stock 27.2.0 installation first, or preserve your other mod before proceeding. An update to a different game version requires a compatible skin.
4. In the extracted download, open `skin/fm_Data/` and copy its **contents** into the game's existing `fm_Data/` folder. Merge the folders and replace the matching files. The destination should end in `fm_Data/StreamingAssets/aa/catalog.bin`, with only one `fm_Data` in that path. Leave everything else in the game directory in place.
5. Start FM normally. You do not need to select a skin in Preferences, copy anything to a user `skins` folder, or change the game language.

**Pictures.** This copies the skin interface. It leaves your graphics folder and existing club, city, stadium and trophy mappings unchanged. If your picture packs still need mapping, that is a separate setup task. No external picture packs are included in the download.

**Undo.** Close FM and copy your 14 backed-up files back to their original locations. This restores the state you backed up, including any prior mods in those files. Do not mix the catalogs from one version with the bundles from another.

## Optional read-only check

Open PowerShell in the extracted repository folder containing `manifests`. Set `$game` to the game folder containing `fm.exe`. This checks the installed files against the published R7 hashes and writes nothing.

```powershell
$game = 'D:\YourGames\Football Manager 27'
$files = @(Get-Content -Raw -LiteralPath '.\manifests\assets.json' | ConvertFrom-Json)
$mismatches = @(foreach ($f in $files) {
    $path = Join-Path $game $f.path
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { $f.path; continue }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $f.r7_sha256) { $f.path }
})
if ($files.Count -eq 14 -and $mismatches.Count -eq 0) {
    'All 14 files match R7.'
} else {
    'Incomplete or mismatched R7 install. Check the manifest and these paths:'
    $mismatches
}
```
