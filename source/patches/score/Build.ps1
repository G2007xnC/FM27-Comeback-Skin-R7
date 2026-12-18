#Requires -Version 7.0
param([Parameter(Mandatory)][string]$Game)
$ErrorActionPreference = 'Stop'
$refs = [System.Collections.Generic.List[Microsoft.CodeAnalysis.MetadataReference]]::new()
foreach ($name in @(
    'dotnet/System.Private.CoreLib.dll','dotnet/System.Runtime.dll','dotnet/System.Collections.dll',
    'dotnet/System.IO.Compression.dll','dotnet/System.Linq.dll','dotnet/netstandard.dll','BepInEx/core/Il2CppInterop.Common.dll','BepInEx/core/BepInEx.Core.dll','BepInEx/core/BepInEx.Unity.IL2CPP.dll',
    'BepInEx/core/Il2CppInterop.Runtime.dll','BepInEx/core/0Harmony.dll',
    'BepInEx/interop/Il2Cppmscorlib.dll','BepInEx/interop/Il2CppSystem.dll','BepInEx/interop/Unity.Addressables.dll','BepInEx/interop/SI.Bindable.dll','BepInEx/interop/SI.Core.dll','BepInEx/interop/FM.UI.dll','BepInEx/interop/SI.Input.dll','BepInEx/interop/UnityEngine.TextRenderingModule.dll','BepInEx/interop/UnityEngine.TextCoreTextEngineModule.dll','BepInEx/interop/UnityEngine.CoreModule.dll',
    'BepInEx/interop/UnityEngine.UIElementsModule.dll','BepInEx/interop/UnityEngine.TextCoreFontEngineModule.dll'
)) {
    $path = (Get-Item -LiteralPath (Join-Path $Game $name)).FullName
    $refs.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile($path))
}
$source = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'TeamText.cs'))
$tree = [Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($source)
$clubSource=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'ClubNames.cs'))
$clubTree=[Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($clubSource)
$resourceFile=Join-Path $PSScriptRoot 'names.gz'
if(!(Test-Path -LiteralPath $resourceFile)){throw 'Generate the English name index with build_names.py first.'}
$provider=[Func[IO.Stream]]{[IO.File]::OpenRead($resourceFile)}
$resources=[Microsoft.CodeAnalysis.ResourceDescription[]]@([Microsoft.CodeAnalysis.ResourceDescription]::new('clubs.gz',$provider,$false))
$options = [Microsoft.CodeAnalysis.CSharp.CSharpCompilationOptions]::new(
    [Microsoft.CodeAnalysis.OutputKind]::DynamicallyLinkedLibrary
).WithOptimizationLevel([Microsoft.CodeAnalysis.OptimizationLevel]::Release).WithDeterministic($true)
$compilation = [Microsoft.CodeAnalysis.CSharp.CSharpCompilation]::Create(
    'ComebackScoreText', [Microsoft.CodeAnalysis.SyntaxTree[]]@($tree,$clubTree), $refs, $options)
$buffer = [IO.MemoryStream]::new()
try {
    $result = $compilation.Emit($buffer,$null,$null,$null,$resources)
    foreach ($d in $result.Diagnostics) {
        if ($d.Severity -in 'Warning','Error') { Write-Output $d.ToString() }
    }
    if (!$result.Success) { throw 'Build failed' }
    $relative = 'BepInEx/plugins/ComebackScoreText/ComebackScoreText.dll'
    $file = Join-Path $PSScriptRoot "package/$relative"
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($file))
    [IO.File]::WriteAllBytes($file,$buffer.ToArray())
    Get-FileHash -LiteralPath $file
} finally { $buffer.Dispose() }
