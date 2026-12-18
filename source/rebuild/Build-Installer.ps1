#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PayloadDirectory,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$InstallerSource = (Join-Path $PSScriptRoot '../installer')
)
$ErrorActionPreference = 'Stop'
$src = (Resolve-Path -LiteralPath $InstallerSource).ProviderPath
$payload = (Resolve-Path -LiteralPath $PayloadDirectory).ProviderPath
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $out) { throw 'Choose a new output directory. No output was overwritten.' }
$metadata = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'expected.json') | ConvertFrom-Json
$props = @($metadata.payload.PSObject.Properties)
$files = @(Get-ChildItem -LiteralPath $payload -Force)
if ($props.Count -lt 17 -or $files.Count -ne $props.Count) { throw 'Payload inventory does not match expected.json.' }
$names = [string[]]@($props | ForEach-Object { $_.Name })
[Array]::Sort($names,[StringComparer]::Ordinal)
foreach ($key in $names) {
    $file = Get-Item -LiteralPath (Join-Path $payload $key)
    if ($file.PSIsContainer -or $file.Length -ne $metadata.payload.$key.bytes -or
        (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash -ne $metadata.payload.$key.sha256) {
        throw "Unrecognized payload stream $key."
    }
}
$framework = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319'
$compiler = (Get-Item -LiteralPath (Join-Path $framework 'csc.exe')).FullName
$cs = 'Files.cs','Installer.cs','PhotoData.cs','Pictures.cs','Plans.cs','BoardData.cs','Options.cs','SetupUI.cs','UserPackage.cs'
$sourcePaths = @($cs | ForEach-Object { (Get-Item -LiteralPath (Join-Path $src $_)).FullName })
$manifest = (Get-Item -LiteralPath (Join-Path $src 'Setup.manifest')).FullName
$refNames = 'WindowsBase','PresentationCore','System.Xaml','System.Windows.Forms','System.Drawing'
[void][IO.Directory]::CreateDirectory($out)
$exe = Join-Path $out 'ComebackSkinSetup.exe'
$options = @('/nologo','/target:winexe','/optimize+','/platform:anycpu',"/win32manifest:$manifest","/out:$exe","/lib:$framework/WPF")
$options += @($refNames | ForEach-Object { '/reference:{0}.dll' -f $_ })
$options += @($names | ForEach-Object { '/resource:{0},payload.{1}' -f (Join-Path $payload $_),$_ })
& $compiler @options @sourcePaths
if ($LASTEXITCODE) { throw "Compiler exited with $LASTEXITCODE." }
Write-Output ("Built {0} bytes. Raw SHA-256 {1}" -f (Get-Item -LiteralPath $exe).Length,(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash)
Write-Output 'The generated installer has not been executed. Use compare_executables.py for the static comparison.'
