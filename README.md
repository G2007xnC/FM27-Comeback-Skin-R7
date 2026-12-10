# FM27 Comeback Skin 1.9.6 — unofficial 27.2.0 update (R7)

An English installer and a frozen copy of the 14 skin files for **Football Manager 27, Windows Steam, version 27.2.0**. The original Comeback Skin is by [FM Extra Time](https://fmextratime.com/downloads/comeback-skin/). This compatibility update is independent. The installer language does not change your in-game language.

## Install

1. Close Football Manager 27. Download [the R7 English installer ZIP](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7/FM27-Comeback-Skin-27.2.0-R7-Setup-EN.zip) and extract `ComebackSkinSetup.exe`.
2. Open the installer and select the game folder containing `fm.exe`.
3. To use existing club, city, stadium or trophy picture packs, leave the picture option enabled and select the graphics folder containing your extracted packs. You can turn this off when installing only the skin.
4. Select **Install Skin**. The installer checks the game executable and asset versions. If it rejects a file, stop and check the game version and any other installed skin.

R5 and R6 are supported upgrade paths. To reverse the skin changes, close the game and select **Restore Original**. **Restore Picture Mappings** is a separate action. Keep any backups made by the installer. External picture collections are supplied by their owners.

**Installer ZIP SHA-256**  
`73a9f99dd1b1f544a55acb3d5766daf1839310148ca4eea094072eba2a81eab0`

**Extracted installer SHA-256**  
`e52459d19b88701123b25ea0c98cc1e49e3cc6e39c3182f82c4a04ff5d9e6bc5`

## What changed in R7

The stadium card in Club Information had an extra half-width class. R7 removes that class only on the stadium card. Its picture follows the width of the right column, and the existing labels, picture mappings and automatic scaling remain in place. Long labels can still shorten or wrap in narrow windows.

The Messages list uses its R5 template again. The R6 change to the estimated message row height has been rolled back. R7 makes no general performance or layout change.

## Contents

| Location | Contents |
| --- | --- |
| [release](release/) | Installer download and checksum |
| [skin](skin/) | The 14 frozen R7 resources in their game-relative paths |
| [source/installer](source/installer/) | All seven C# source files used for the release and its Windows application manifest |
| [source/stadium](source/stadium/) | The stadium change, an asset rebuild script, its prerequisites and scope |
| [manifests/assets.json](manifests/assets.json) | SHA-256 of each matching R5 input and released R7 output |
| [SHA256SUMS](SHA256SUMS) | SHA-256 inventory using paths relative to this directory |
| [THIRD_PARTY_NOTICE.md](THIRD_PARTY_NOTICE.md) | Attribution and current permission status |
| [Original Windows 1.9.6 file review](evidence/original-windows-1.9.6.md) | Local file hashes, static review and the limits of the available evidence |

The ZIP is the complete end-user package. The frozen resources are provided for inspection. No save games, gameplay screenshots, third-party picture packs, original skin installer or full vanilla game baseline are included. See the [installer build notes](source/installer/README.md) for the inputs needed to compile a functional installer.

[Download the full R7 snapshot](https://github.com/G2007xnC/FM27-Comeback-Skin-R7/releases/download/R7/FM27-Comeback-Skin-27.2.0-R7-Repository-EN.zip) to get the installer together with the skin, source, notices and file hashes.
