# FM27 Comeback Skin 1.9.6 — unofficial 27.2.0 update (R7.3)

An English installer and a complete copy of the 14 skin files for **Football Manager 27, Windows Steam, version 27.2.0**. The original Comeback Skin is by [FM Extra Time](https://fmextratime.com/downloads/comeback-skin/).

## Install

| R7.3 download | Contents |
| --- | --- |
| [Manual ZIP](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7.3/FM27-Comeback-Skin-27.2.0-R7.3.zip) | The 14 ready-to-use skin files under `fm_Data/` |
| [English installer ZIP](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7.3/FM27-Comeback-Skin-27.2.0-R7.3-Setup-EN.zip) | `ComebackSkinSetup.exe`, with optional picture mapping and restoration |
| [Update from R7.2](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7.3/FM27-Comeback-Skin-27.2.0-R7.3-Update-from-R7.2.zip) | Four files for an existing R7.2 installation. Both full downloads above already include this update. |

**Manual installation.** Close Football Manager 27, back up the 14 matching files and extract the manual ZIP into the game folder containing `fm.exe`. If you are upgrading, keep your original stock backup. See the [manual installation and restore instructions](MANUAL-INSTALL.md).

**English installer**

1. Close Football Manager 27. Download the English installer ZIP above and extract `ComebackSkinSetup.exe`.
2. Open the installer and select the game folder containing `fm.exe`.
3. To use existing club, city, stadium or trophy picture packs, leave the picture option enabled and select the graphics folder containing your extracted packs. You can turn this off when installing only the skin.
4. Select **Install Skin**. The installer checks the game executable and asset versions. If it rejects a file, stop and check the game version and any other installed skin.

| R7.3 file | SHA-256 |
| --- | --- |
| Manual ZIP | `cf775123b01fd51ebd6d56b5ff517f433ec57beaac03a0213373df0b3a5caac4` |
| English installer ZIP | `328176a1d86450a316411b0153f8f924f81f75b70b159d44f97645116701f1e5` |
| Extracted `ComebackSkinSetup.exe` | `324c718e0e8bd977c9ba84f3580de6fb77761bed38edeefe99ec76078a9a3bba` |
| Update from R7.2 | `17315b77d7cab9eebd2f94c8041341e64e02b7512e6acdeb4a433f82608f6780` |

## Source and licenses

The R7 contributors' installer source and build tools are available under the [MIT License](source/LICENSE). The complete skin also contains materials from FM Extra Time and Football Manager. See [what you can reuse](LICENSING.md) for the terms covering the bundles, installer and Archivo font.

- [Edit the whole skin locally](source/skin-build/README.md). Export objects across all 12 bundles, make changes and rebuild a complete 14-file skin. The guide identifies which historical inputs are still unavailable, including the original author's Unity project.
- [Rebuild the earlier compatibility repairs](source/history/README.md). With the matching R3 baseline and the original v1.9.6 skin files, the documented steps cover R3 through R7.
- [Rebuild R7.3 from R7.2](source/skin-build/README.md#rebuild-r73) and check all 14 output files against the published SHA-256 values.
- [Rebuild the installer from separate inputs](source/rebuild/README.md), then [verify it against the published R7.3 installer](source/rebuild/verification.md). The build and comparison can be performed without running the installer.

## Contents

| Location | Contents |
| --- | --- |
| [release](release/) | R7.3 downloads and their checksums |
| [skin](skin/) | The 14 released skin files in their game-relative paths |
| [source/installer](source/installer/) | All seven C# source files used for the release and its Windows application manifest |
| [source/stadium](source/stadium/) | The stadium change, an asset rebuild script, its prerequisites and scope |
| [manifests/assets.json](manifests/assets.json) | SHA-256 for each matching R5, R7, R7.1, R7.2 and R7.3 skin file |
| [SHA256SUMS](SHA256SUMS) | SHA-256 inventory using paths relative to this directory |
| [THIRD_PARTY_NOTICE.md](THIRD_PARTY_NOTICE.md) | Attribution and current permission status |
| [Original Windows 1.9.6 file review](evidence/original-windows-1.9.6.md) | Local file hashes, static review and the limits of the available evidence |

The repository includes the released skin resources for inspection. Save games, gameplay screenshots, third-party picture packs, the original skin installer and the full vanilla game baseline are excluded. See the [installer build notes](source/installer/README.md) for the inputs needed to compile a functional installer.

## Releases

- [R7.3 release notes](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.3)
- [Previous R7.2 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.2)
- [Previous R7.1 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.1)
- [Previous R7 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7) · [Archived R7 README](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/blob/0e02f875ac12f822f236c977f89315d89a5f0af8/README.md)
- [Download the full R7 snapshot](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7/FM27-Comeback-Skin-27.2.0-R7-Repository-EN.zip) to get the R7 installer together with its skin, source, notices and file hashes.
