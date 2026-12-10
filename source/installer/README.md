# English installer source

The seven C# files in this directory are byte-for-byte copies of the source retained for the accepted R7 installer. `Setup.manifest` is the Windows application manifest used for that build. The program targets .NET Framework 4.8 on Windows.

| File | Role |
| --- | --- |
| Files.cs | Recognized hashes for the 14 resource paths |
| Installer.cs | Game version and file checks, installation and restoration |
| PhotoData.cs | Expected hashes for mapping data and placeholders |
| Pictures.cs | Optional graphics setup and restoration |
| Plans.cs | Resource reconstruction plans and file sizes |
| SetupUI.cs | English Windows Forms interface |
| UserPackage.cs | Reads embedded payloads, applies their recipes and displays credits |

The original build used the .NET Framework C# compiler, `/target:winexe`, `/platform:anycpu`, `/optimize+`, this application manifest and references to WindowsBase, PresentationCore, System.Xaml, System.Windows.Forms and System.Drawing. Each compressed data stream was linked under its `payload.*` manifest resource name. To build without taking those streams from the shipped EXE, follow the [independent build and verification instructions](../rebuild/README.md).

Compiling the seven files alone does not produce a functional installer. Its embedded payloads include file reconstruction and restoration data, picture mapping data, placeholders and the font notice. The release ZIP already contains these inside the accepted executable.

## Recover the release inputs

From this directory, run the following in PowerShell 7. The exporter reads the SHA-256-verified ZIP using a static PE metadata reader. It does not run the installer or load it as an assembly. It was checked against the released ZIP and recovered all 23 linked streams.

```powershell
./Export-LinkedResources.ps1 -Archive ../../release/FM27-Comeback-Skin-27.2.0-R7-Setup-EN.zip -NewDirectory ./payload
```

To build with the matching .NET Framework compiler on Windows, use the following in the same directory. The output file must be new.

```powershell
$framework = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319'
$output = Join-Path $PWD 'ComebackSkinSetup.exe'
if (Test-Path -LiteralPath $output) { throw 'Choose a new output file.' }
$cs = 'Files.cs','Installer.cs','PhotoData.cs','Pictures.cs','Plans.cs','SetupUI.cs','UserPackage.cs'
$refs = 'WindowsBase','PresentationCore','System.Xaml','System.Windows.Forms','System.Drawing'
$argsList = @('/nologo','/target:winexe','/optimize+','/platform:anycpu','/win32manifest:Setup.manifest',"/out:$output","/lib:$framework/WPF")
$argsList += @($refs | ForEach-Object { "/reference:$_.dll" })
$argsList += @(Get-ChildItem -LiteralPath ./payload -File | Sort-Object Name | ForEach-Object { "/resource:$($_.FullName),payload.$($_.Name)" })
& (Join-Path $framework 'csc.exe') @argsList @cs
if ($LASTEXITCODE) { throw "Compiler exited with $LASTEXITCODE" }
```

This recipe reuses the embedded release data. The [independent verification](../rebuild/verification.md) regenerated all 23 streams from separate inputs and used ordinal resource-name ordering to rebuild the EXE. All bytes outside the compiler timestamp and module identifier fields matched. The fresh EXE has its own SHA-256.
