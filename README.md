# FM27 Comeback Skin 1.9.6 — unofficial 27.2.0 update (R7.5)

An English installer and a complete copy of the 14 skin files for **Football Manager 27, Windows Steam, version 27.2.0**. The original Comeback Skin is by [FM Extra Time](https://fmextratime.com/downloads/comeback-skin/).

## Install

| R7.5 download | Contents |
| --- | --- |
| [Manual ZIP](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7.5/FM27-Comeback-Skin-27.2.0-R7.5.zip) | The 14 ready-to-use skin files under `fm_Data/` |
| [English installer ZIP](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7.5/FM27-Comeback-Skin-27.2.0-R7.5-Setup-EN.zip) | `ComebackSkinSetup.exe`, with optional picture mapping and restoration |
| [Update from R7.4](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7.5/FM27-Comeback-Skin-27.2.0-R7.5-Update-from-R7.4.zip) | Six files for R7.3 or R7.4. Both full downloads above already include this update. |

**Manual installation.** Close Football Manager 27, back up the 14 matching files and extract the manual ZIP into the game folder containing `fm.exe`. If you are upgrading, keep your original stock backup. See the [manual installation and restore instructions](MANUAL-INSTALL.md).

**English installer**

1. Close Football Manager 27. Download the English installer ZIP above and extract `ComebackSkinSetup.exe`.
2. Open the installer and select the game folder containing `fm.exe`.
3. To use existing club, city, stadium or trophy picture packs, leave the picture option enabled and select the graphics folder containing your extracted packs. You can turn this off when installing only the skin.
4. Select **Install Skin**. The installer checks the game executable and asset versions. If it rejects a file, stop and check the game version and any other installed skin.

| R7.5 file | SHA-256 |
| --- | --- |
| Manual ZIP | `4450b422e762a4b7d8b714e42dcbadba8b06d80a5ddeb70bf57d229a01716836` |
| English installer ZIP | `42029123175e07d474078970b4eeb11058a1a2b46c906fd8508903ad6b575016` |
| Extracted `ComebackSkinSetup.exe` | `e0d444b484022fa14d987453bd666eb10c5bda610571dc5e6694555af8a0b4e5` |
| Update from R7.4 | `5fe7e698e4b32aaa6041ed7de36bc57c90ac6fb9c163f514e348a9e9161f0e2d` |

## Source and licenses

The R7 contributors' installer source and build tools are available under the [MIT License](source/LICENSE). The complete skin also contains materials from FM Extra Time and Football Manager. See [what you can reuse](LICENSING.md) for the terms covering the bundles, installer and Archivo font.

- [Edit the whole skin locally](source/skin-build/README.md). Export objects across all 12 bundles, make changes and rebuild a complete 14-file skin. The guide identifies which historical inputs are still unavailable, including the original author's Unity project.
- [Rebuild the earlier compatibility repairs](source/history/README.md). With the matching R3 baseline and the original v1.9.6 skin files, the documented steps cover R3 through R7.
- [Rebuild R7.5 from R7.3](source/skin-build/README.md#rebuild-r75) and check all 14 output files against the published SHA-256 values.
- [Rebuild the installer from separate inputs](source/rebuild/README.md), then [verify it against the published R7.5 installer](source/rebuild/verification.md). The build and comparison can be performed without running the installer.

## Contents

| Location | Contents |
| --- | --- |
| [release](release/) | R7.5 downloads and their checksums |
| [skin](skin/) | The 14 released skin files in their game-relative paths |
| [source/installer](source/installer/) | All seven C# source files used for the release and its Windows application manifest |
| [source/stadium](source/stadium/) | The stadium change, an asset rebuild script, its prerequisites and scope |
| [manifests/assets.json](manifests/assets.json) | SHA-256 for each matching R5, R7, R7.1, R7.2, R7.3, R7.4 and R7.5 skin file |
| [SHA256SUMS](SHA256SUMS) | SHA-256 inventory using paths relative to this directory |
| [THIRD_PARTY_NOTICE.md](THIRD_PARTY_NOTICE.md) | Attribution and current permission status |
| [Original Windows 1.9.6 file review](evidence/original-windows-1.9.6.md) | Local file hashes, static review and the limits of the available evidence |

The repository includes the released skin resources for inspection. Save games, gameplay screenshots, third-party picture packs, the original skin installer and the full vanilla game baseline are excluded. See the [installer build notes](source/installer/README.md) for the inputs needed to compile a functional installer.

## Releases

- [R7.5 release notes](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.5)
- [Previous R7.4 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.4)
- [Previous R7.3 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.3)
- [Previous R7.2 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.2)
- [Previous R7.1 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7.1)
- [Previous R7 release](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/tag/R7) · [Archived R7 README](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/blob/0e02f875ac12f822f236c977f89315d89a5f0af8/README.md)
- [Download the full R7 snapshot](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7/FM27-Comeback-Skin-27.2.0-R7-Repository-EN.zip) to get the R7 installer together with its skin, source, notices and file hashes.
