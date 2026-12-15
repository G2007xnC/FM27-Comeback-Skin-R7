# FM27 Comeback Skin 1.9.6 — unofficial 27.2.1 update (R7.6.1)

For **Football Manager 27, Windows Steam, version 27.2.1**. The original Comeback Skin is by [FM Extra Time](https://fmextratime.com/downloads/comeback-skin/).

## Choose one download

| Download | What you get |
| --- | --- |
| [English installer](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/v7.6.1/FM27-Comeback-Skin-27.2.1-R7.6.1-Setup-EN.zip) | Choose either version in the installer. Includes optional picture setup and restore. |
| [Manual ZIP with map](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/v7.6.1/FM27-Comeback-Skin-27.2.1-R7.6.1.zip) | Show the travel map before team selection. |
| [Manual ZIP without map](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/v7.6.1/FM27-Comeback-Skin-27.2.1-R7.6.1-No-PreMatch-Map.zip) | Go straight to team selection. |

Each manual ZIP contains all 14 files. The installer includes both versions and works on its own.

## Install or switch versions

Close FM and keep a backup of the 14 original files.

1. Extract `ComebackSkinSetup.exe` and select the game folder containing `fm.exe`.
2. Choose **With map** to see the travel map or **Skip map** for direct team selection.
3. To map existing picture packs, enable the picture option and select their graphics folder. Leave it off to keep your current picture mappings.
4. Click **Install Skin**. To switch later, change the map option and click **Install Skin** again. **Restore Original** restores all 14 stock files. **Restore Picture Mappings** is also available separately.

For manual installation, extract one manual ZIP into the folder containing `fm.exe`, merge `fm_Data` and replace all 14 files. See [manual installation and restore](MANUAL-INSTALL.md).

## Checksums

| File | SHA-256 |
| --- | --- |
| English installer | `e928e4c1cacf7b1851b2412e95846dc007d6e2050329625996d0fb6ed129eb5e` |
| Manual ZIP with map | `2478cdea7a306730c80829703cba2ffd843950c760a56cc4178f30a12fb9ea2f` |
| Manual ZIP without map | `2925fd9883752811ec0cbece7eb4a67eb17e3db1847ce98feb5e830f43712f50` |
| Extracted `ComebackSkinSetup.exe` | `c18728123dbc63b6f8446f4a005d29f5da8e419a80bdecb3dee022206e26a6e9` |

The rebuilt manual ZIPs match the published files byte for byte. The checksums identify this release. They do not verify in-game appearance or interaction.

## Source and licenses

The R7 contributors' installer source and build tools are available under the [MIT License](source/LICENSE). The complete skin also contains materials from FM Extra Time and Football Manager. See [what you can reuse](LICENSING.md) for the terms covering the bundles, installer and Archivo font.

- [Edit the whole skin locally](source/skin-build/README.md). Export objects across all 12 bundles, make changes and rebuild a complete 14-file skin. The guide identifies which historical inputs are still unavailable, including the original author's Unity project.
- [Rebuild the earlier compatibility repairs](source/history/README.md). With the matching R3 baseline and the original v1.9.6 skin files, the documented steps cover R3 through R7.
- [Rebuild both R7.6.1 skins from R7.6](source/skin-build/README.md#rebuild-both-r761-packages) and verify every file in both ZIPs.
- [Rebuild the installer from separate inputs](source/rebuild/README.md), then [verify it against the published R7.6.1 installer](source/rebuild/verification.md). The build and comparison can be performed without running the installer.

## Contents

| Location | Contents |
| --- | --- |
| [release](release/) | R7.6.1 downloads and their checksums |
| [skin](skin/) | The 14 standard R7.6.1 files with the map, in their game-relative paths |
| [source/installer](source/installer/) | All seven C# source files used for the release and its Windows application manifest |
| [source/stadium](source/stadium/) | The stadium change, an asset rebuild script, its prerequisites and scope |
| [manifests/assets.json](manifests/assets.json) | SHA-256 for both R7.6.1 variants and earlier versions |
| [SHA256SUMS](SHA256SUMS) | SHA-256 inventory using paths relative to this directory |
| [THIRD_PARTY_NOTICE.md](THIRD_PARTY_NOTICE.md) | Attribution and current permission status |
| [Original Windows 1.9.6 file review](evidence/original-windows-1.9.6.md) | Local file hashes, static review and the limits of the available evidence |

The repository includes the released skin resources for inspection. Save games, gameplay screenshots, third-party picture packs, the original skin installer and the full vanilla game baseline are excluded. See the [installer build notes](source/installer/README.md) for the inputs needed to compile a functional installer.

## Releases

- [R7.6.1 release notes](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/v7.6.1)
- [Previous R7.5 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.5)
- [Previous R7.4 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.4)
- [Previous R7.3 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.3)
- [Previous R7.2 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.2)
- [Previous R7.1 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.1)
- [Previous R7 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7) · [Archived R7 README](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/blob/0e02f875ac12f822f236c977f89315d89a5f0af8/README.md)
- [Download the full R7 snapshot](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7/FM27-Comeback-Skin-27.2.0-R7-Repository-EN.zip) to get the R7 installer together with its skin, source, notices and file hashes.
