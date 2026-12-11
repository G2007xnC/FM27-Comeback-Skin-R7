# R7.4 English Windows installer

The seven C# files and Windows manifest in this directory build `ComebackSkinSetup.exe` for .NET Framework 4.8. The setup installs the 14 R7.4 skin files, restores the stock game files and optionally manages existing picture packs.

`Files.cs` lists the accepted file hashes. `Plans.cs` describes how the embedded streams reconstruct the stock and skin files. `Installer.cs` verifies inputs and handles rollback. Picture mapping and image checks are in `Pictures.cs`, `PhotoData.cs` and `UserPackage.cs`. The form and its install and restore buttons are in `SetupUI.cs`.

Follow the [build and verification guide](../rebuild/) to compile a functional installer from the source and input data. To inspect the embedded streams of the released ZIP on PowerShell 7, run the following from this directory with the ZIP in your current working directory.

```powershell
./Export-LinkedResources.ps1 -Archive ./FM27-Comeback-Skin-27.2.0-R7.4-Setup-EN.zip -NewDirectory ./payload
```

City packs have separate team and stadium indexes. Team matches take priority, followed by the club stadium. A number shared by a team and an unrelated stadium cannot cross these indexes.
