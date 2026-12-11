$ErrorActionPreference = 'Stop'
$framework = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319'
$out = Join-Path ([IO.Path]::GetTempPath()) ('R74-' + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($out)
Write-Output "Test files are in $out"
$sources = @((Join-Path $PSScriptRoot 'PictureCases.cs'),(Join-Path $PSScriptRoot '../installer/Pictures.cs'))
$runner = Join-Path $out 'PictureCases.exe'
$manifest = Join-Path $PSScriptRoot '../installer/Setup.manifest'
& "$framework/csc.exe" /nologo /target:exe "/out:$runner" "/win32manifest:$manifest" "/lib:$framework/WPF" /reference:WindowsBase.dll /reference:PresentationCore.dll /reference:System.Xaml.dll /reference:System.Drawing.dll @sources
if ($LASTEXITCODE -ne 0) { throw 'Compilation failed' }
& $runner
if ($LASTEXITCODE -ne 0) { throw 'Picture mapping test failed' }
