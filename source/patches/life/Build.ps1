#Requires -Version 7.0
param([Parameter(Mandatory)][string]$Game)
$ErrorActionPreference = 'Stop'
$refs = [System.Collections.Generic.List[Microsoft.CodeAnalysis.MetadataReference]]::new()
foreach ($name in @(
    'dotnet/System.Private.CoreLib.dll','dotnet/System.Runtime.dll','dotnet/System.Collections.dll',
    'dotnet/System.Reflection.Emit.dll','dotnet/System.Console.dll','dotnet/System.Reflection.Emit.ILGeneration.dll','dotnet/System.Reflection.Primitives.dll','dotnet/System.Linq.dll','dotnet/netstandard.dll','BepInEx/core/Il2CppInterop.Common.dll','BepInEx/core/BepInEx.Core.dll','BepInEx/core/BepInEx.Unity.IL2CPP.dll',
    'BepInEx/core/Il2CppInterop.Runtime.dll','BepInEx/core/0Harmony.dll',
    'BepInEx/interop/Il2Cppmscorlib.dll','BepInEx/interop/Il2CppSystem.dll','BepInEx/interop/Unity.Addressables.dll','BepInEx/interop/SI.Bindable.dll','BepInEx/interop/SI.Core.dll','BepInEx/interop/FM.UI.dll','BepInEx/interop/SI.Input.dll','BepInEx/interop/UnityEngine.TextRenderingModule.dll','BepInEx/interop/UnityEngine.TextCoreTextEngineModule.dll','BepInEx/interop/UnityEngine.CoreModule.dll',
    'BepInEx/interop/UnityEngine.UIElementsModule.dll','BepInEx/plugins/FM27PersonalLife/FM27PersonalLife.dll'
)) {
    $path = (Get-Item -LiteralPath (Join-Path $Game $name)).FullName
    $refs.Add([Microsoft.CodeAnalysis.MetadataReference]::CreateFromFile($path))
}
$source = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'PanelBounds.cs'))
$tree = [Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($source)
$navigation = [Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'LifeNavigation.cs')))
$options = [Microsoft.CodeAnalysis.CSharp.CSharpCompilationOptions]::new(
    [Microsoft.CodeAnalysis.OutputKind]::DynamicallyLinkedLibrary
).WithOptimizationLevel([Microsoft.CodeAnalysis.OptimizationLevel]::Release).WithDeterministic($true)
$compilation = [Microsoft.CodeAnalysis.CSharp.CSharpCompilation]::Create(
    'FMLifePanelBounds', [Microsoft.CodeAnalysis.SyntaxTree[]]@($tree,$navigation), $refs, $options)
$buffer = [IO.MemoryStream]::new()
try {
    $result = $compilation.Emit($buffer)
    foreach ($d in $result.Diagnostics) {
        if ($d.Severity -in 'Warning','Error') { Write-Output $d.ToString() }
    }
    if (!$result.Success) { throw 'Build failed' }
    $relative = 'BepInEx/plugins/FMLifePanelBounds/FMLifePanelBounds.dll'
    $file = Join-Path $PSScriptRoot "package/$relative"
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($file))
    [IO.File]::WriteAllBytes($file,$buffer.ToArray())
    Get-FileHash -LiteralPath $file
} finally { $buffer.Dispose() }
