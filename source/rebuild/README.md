# Build the R7.6.2 English installer

Run from the repository root. Supply a stock Windows Steam FM27 27.2.1 tree with the 14 original files, the standard `skin/` directory, the [manual ZIP without the map](../../release/) extracted into `../no-map` and the original 1.9.6 `clubpics/` directory containing its team mapping and two placeholders. Use new output directories under an existing parent.

The release used CPython 3.12.14, classic zlib 1.3.2 and Git 2.55.0.windows.5. The exact compression settings affect the reconstruction plans and hashes. Compilation requires Windows, PowerShell and the 64-bit .NET Framework 4.x compiler with WPF reference assemblies.

```powershell
./source/installer/Export-LinkedResources.ps1 -Archive ../FM27-Comeback-Skin-27.2.1-R7.6.2-Setup-EN.zip -NewDirectory ../streams
python source/rebuild/rebuild_payloads.py --patches ../streams --stock ../stock --skin ./skin --no-map ../no-map --club-data ../original/clubpics --font-license ./licenses/Archivo-OFL-1.1.txt --output ../payload
./source/rebuild/Build-Installer.ps1 -PayloadDirectory ../payload -OutputDirectory ../compiled
python source/rebuild/compare_executables.py --rebuilt ../compiled/ComebackSkinSetup.exe
```

The export step reads the verified setup ZIP without running it. The rebuild regenerates the 28 skin resources and checks the nine optional resources. To build those nine from their own inputs instead, see [optional patch sources](../patches/). The compiler links all 37 resources. The verifier compares all remaining bytes after normalizing the compiler timestamp and module identifier fields. For a direct comparison, add `--released` followed by the path to the EXE extracted from the official R7.6.2 installer ZIP. To distribute an installer ZIP, archive only `ComebackSkinSetup.exe` at the ZIP root.

See [verification results](verification.md) and [expected.json](expected.json) for the release identifiers.

Run `./source/rebuild/Test-Pictures.ps1` on Windows to compile the picture mapper against synthetic teams and image packs. The test writes its fixtures into a new temporary directory and prints the path.
