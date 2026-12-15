# R7.6.1 English Windows installer

The seven C# files and Windows manifest in this directory build `ComebackSkinSetup.exe` for .NET Framework 4.8. The setup installs either set of 14 R7.6.1 skin files, restores the stock game files and optionally manages existing picture packs.

Under **Pre-match map**, choose **Skip map** to go directly to team selection or **With map** to show the travel map first. Click **Install Skin** to apply your choice. A clean install defaults to **Skip map**. The installer reads an existing R7.6.1 selection when it recognizes the game folder. Your manual choice takes priority if you browse to another folder.

`Files.cs` lists the accepted file hashes. `Plans.cs` describes how the embedded streams reconstruct the stock and skin files. `Installer.cs` verifies inputs and handles rollback. Picture mapping and image checks are in `Pictures.cs`, `PhotoData.cs` and `UserPackage.cs`. The form and its install and restore buttons are in `SetupUI.cs`.

Follow the [build and verification guide](../rebuild/) to compile a functional installer from the source and input data. To inspect the embedded streams of the released ZIP on PowerShell 7, run the following from this directory with the ZIP in your current working directory.

```powershell
./Export-LinkedResources.ps1 -Archive ./FM27-Comeback-Skin-27.2.1-R7.6.1-Setup-EN.zip -NewDirectory ./payload
```

City packs have separate team and stadium indexes. Team matches take priority, followed by the club stadium. A number shared by a team and an unrelated stadium cannot cross these indexes.

## Picture pack compatibility

Point the installer at the actual graphics folder with extracted packs. The scanner reads each pack's `config.xml` and resolves its `from` paths. The target under `graphics/pictures/` determines the ID type.

| Target | Usage |
| --- | --- |
| `club/ID/city`, `team/ID/city`, `stadium/ID/city` | City images in any folder language |
| `club/ID/background`, `team/ID/background` | City images |
| `stadium/ID/stadium`, `stadium/ID/background` | Stadium interior or exterior |
| `club/ID/stadium`, `team/ID/stadium` | Club stadium fallback |
| `comp/ID/trophy` | Competition trophy for IDs above 7 |

For older city packs that reuse stadium targets, the scanner still recognizes City or Cities in the pack folder name. A stadium background without a city marker can be ambiguous. Prefer explicit `city` targets when authoring packs. The scanner looks for JPG, JPEG, PNG, GIF and WebP. WebP requires a working Windows decoder. A unique filename can recover a moved subfolder inside the pack. The first available file for a given ID in each index wins.

Run **Set Up Pictures Only** after changing packs. The game uses the generated team mappings until they are regenerated. Team associations come from the bundled team map. Custom IDs outside that table, unknown target formats, archives and loose pictures without a matching config may have no match. Picture setup is optional. The **Pre-match map** selection works independently of the picture packs.
