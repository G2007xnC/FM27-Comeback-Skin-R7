#Requires -Version 7
param([Parameter(Mandatory)][string]$Game,[Parameter(Mandatory)][string]$PayloadDirectory)
$ErrorActionPreference='Stop'
$meta=Get-Content -LiteralPath "$PSScriptRoot\..\rebuild\expected.json" -Raw | ConvertFrom-Json
foreach($name in 'life','score'){
    & "$PSScriptRoot\$name\Build.ps1" -Game $Game | Out-Null
}
$files=@{
    fullWidth='life\package\BepInEx\plugins\FMLifePanelBounds\FMLifePanelBounds.dll'
    scoreText='score\package\BepInEx\plugins\ComebackScoreText\ComebackScoreText.dll'
}
foreach($key in $files.Keys){
    $path=Join-Path $PSScriptRoot $files[$key]
    $memory=[IO.MemoryStream]::new()
    $stream=[IO.Compression.GZipStream]::new($memory,[IO.Compression.CompressionLevel]::Optimal,$true)
    try{$data=[IO.File]::ReadAllBytes($path);$stream.Write($data,0,$data.Length)} finally {$stream.Dispose()}
    $memory.Position=0
    if((Get-FileHash -InputStream $memory).Hash -ne $meta.payload.$key.sha256){throw "Different compiled patch: $key"}
    $target=Join-Path $PayloadDirectory $key
    $out=[IO.File]::Open($target,[IO.FileMode]::CreateNew)
    try{$memory.WriteTo($out)}finally{$out.Dispose();$memory.Dispose()}
}
foreach($key in 'boardFiles','fullWidth','scoreText','s0board_map','s1board_map','s13board_map','s0board_no_map','s1board_no_map','s13board_no_map'){
    if((Get-FileHash -LiteralPath (Join-Path $PayloadDirectory $key)).Hash -ne $meta.payload.$key.sha256){throw $key}
}
Write-Output 'PASS nine optional patch resources.'