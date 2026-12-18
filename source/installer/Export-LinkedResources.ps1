#Requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Archive,
    [Parameter(Mandatory)][string]$NewDirectory
)

$ErrorActionPreference = 'Stop'
$archivePath = (Resolve-Path -LiteralPath $Archive).ProviderPath
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($NewDirectory)
if ([IO.File]::Exists($out) -or [IO.Directory]::Exists($out)) { throw 'Choose a new output directory.' }
if (!(Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($out)) -PathType Container)) { throw 'Output parent does not exist.' }
$metadataPath = Join-Path $PSScriptRoot '../rebuild/expected.json'
$release = Get-Content -Raw -LiteralPath $metadataPath | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash -ne $release.release_zip_sha256) {
    throw 'The archive is not the released R7.6.2 installer.'
}

# Read the PE metadata as bytes. Do not execute the program or load it as an assembly.
$archiveFile = [IO.Compression.ZipFile]::OpenRead($archivePath)
try {
    if ($archiveFile.Entries.Count -ne 1 -or $archiveFile.Entries[0].FullName -cne 'ComebackSkinSetup.exe') { throw 'Unexpected archive contents.' }
    $memory = [IO.MemoryStream]::new()
    try {
        $inputStream = $archiveFile.Entries[0].Open()
        try { $inputStream.CopyTo($memory) } finally { $inputStream.Dispose() }
        $memory.Position = 0
        $pe = [Reflection.PortableExecutable.PEReader]::new($memory)
        try {
            $metadata = [Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
            $resources = $pe.PEHeaders.CorHeader.ResourcesDirectory
            $data = $pe.GetSectionData($resources.RelativeVirtualAddress)
            $expected = @($release.payload.PSObject.Properties.Name)
            $found = [Collections.Generic.Dictionary[string,byte[]]]::new([StringComparer]::Ordinal)
            foreach ($h in $metadata.ManifestResources) {
                $r = $metadata.GetManifestResource($h)
                $name = $metadata.GetString($r.Name)
                if (!$r.Implementation.IsNil -or !$name.StartsWith('payload.', [StringComparison]::Ordinal)) { throw 'Unexpected external or unrecognized resource.' }
                $key = $name.Substring(8)
                if ($expected -cnotcontains $key -or $found.ContainsKey($key)) { throw "Unexpected resource $name" }
                $offset = [int]$r.Offset
                if ($offset -lt 0 -or $offset -gt $resources.Size - 4) { throw 'Invalid resource offset.' }
                $reader = $data.GetReader($offset, ($resources.Size - $offset))
                $length = $reader.ReadInt32()
                if ($length -lt 0 -or $length -gt $reader.RemainingBytes) { throw 'Invalid resource length.' }
                $found.Add($key, $reader.ReadBytes($length))
            }
            if ($found.Count -ne $expected.Count) { throw 'A required embedded resource is missing.' }
            [void][IO.Directory]::CreateDirectory($out)
            foreach ($key in $expected) { [IO.File]::WriteAllBytes((Join-Path $out $key), $found[$key]) }
        } finally { $pe.Dispose() }
    } finally { $memory.Dispose() }
} finally { $archiveFile.Dispose() }
