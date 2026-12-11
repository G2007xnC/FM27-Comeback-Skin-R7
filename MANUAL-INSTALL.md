# Install or restore R7.2

For Football Manager 27.2.0 on Windows Steam. The full package includes two catalogs and twelve bundles.

1. Close Football Manager. In Steam, open **Manage → Browse local files** for Football Manager 27. This opens the folder containing `fm.exe`.
2. On a stock installation, back up the 14 matching files from `fm_Data/StreamingAssets/aa/` outside the game directory, keeping their subfolders. The files are `catalog.bin`, `catalog.hash` and the twelve bundles listed in the [file manifest](manifests/assets.json).
3. If upgrading from an earlier R7 installation, keep your original stock backup. A manual backup of the current files also lets you return to that exact version.
4. Extract the manual ZIP directly into the folder containing `fm.exe`. Merge folders and replace the 14 matching files. Start FM normally.

**Restore.** Close FM and copy your complete backup back to its original paths. Keep the two catalogs and the twelve bundles from the same backup together.


## Player Header Patch for R7.1

Apply this package only to an existing R7.1 installation. Close FM, back up the three matching R7.1 files, then extract the patch into the folder containing `fm.exe`. To return to R7.1, restore those three files together. You can upgrade from the patch using either full R7.2 package.

## English installer

Close FM, extract `ComebackSkinSetup.exe` from the installer ZIP and open it. Select the folder containing `fm.exe`. To map existing picture packs, select the graphics folder containing the packs. Clear the picture option for a skin-only install. Choose **Install Skin**.

Use **Restore Original** to restore the 14 stock game files. **Restore Picture Mappings** restores the mappings previously backed up by the installer.
