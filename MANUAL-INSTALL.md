# Install or restore R7.5

For Football Manager 27.2.0 on Windows Steam. The full package includes two catalogs and twelve bundles.

1. Close Football Manager. In Steam, open **Manage → Browse local files** for Football Manager 27. This opens the folder containing `fm.exe`.
2. On a stock installation, back up the 14 matching files from `fm_Data/StreamingAssets/aa/` outside the game directory, keeping their subfolders. The files are `catalog.bin`, `catalog.hash` and the twelve bundles listed in the [file manifest](manifests/assets.json).
3. If upgrading from an earlier R7 installation, keep your original stock backup. A manual backup of the current files also lets you return to that exact version.
4. Extract the manual ZIP directly into the folder containing `fm.exe`. Merge folders and replace the 14 matching files. Start FM normally.

**Upgrading from R7.3 or R7.4.** Extract the six-file update into the same folder and keep the other eight files. Use the full download for all other versions. For packs using stadium IDs, rerun picture mapping if you last mapped them before R7.4.

**Restore.** Close FM and copy your complete backup back to its original paths. Keep the two catalogs and the twelve bundles from the same backup together.

## English installer

Close FM, extract `ComebackSkinSetup.exe` from the installer ZIP and open it. Select the folder containing `fm.exe`. To map existing picture packs, select the graphics folder containing the packs. Clear the picture option for a skin-only install. Choose **Install Skin**.

Use **Restore Original** in the R7.5 installer to restore the 14 stock game files, including after a manual install. **Restore Picture Mappings** restores the mappings previously backed up by the installer.
