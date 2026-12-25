# Test helper of test_package.py: makes choices with the package's own Core.ps1, as the window does, and keeps the files
# each choice produced. -Cases = JSON list of {name, preset, on: [], off: [], ini: {"Section|Key": value}}.
param([string]$Pkg, [string]$Cases, [string]$Out)
$ErrorActionPreference = 'Stop'
$PackageDir = (Resolve-Path -LiteralPath $Pkg).ProviderPath
$SetupDir = Join-Path $PackageDir 'setup'
$Version = 'test'; $ExpectedExeSha = ''
. (Join-Path $SetupDir 'lib\Core.ps1')
Set-Language 'en'
$err = Test-Package
if ($err) { throw $err }
$clean = [IO.File]::ReadAllText($IniPath)
foreach ($c in (Read-Json $Cases)) {
    [IO.File]::WriteAllText($IniPath, $clean, $Utf8NoBom)
    if ($c.ini) { $v = [ordered]@{}; foreach ($p in $c.ini.PSObject.Properties) { $v[$p.Name] = [string]$p.Value }; Set-IniValues $v }
    if ($c.preset) {
        $states = Get-PresetStates $c.preset
        foreach ($i in $c.on) { $states[$i] = $true }
        foreach ($i in $c.off) { $states[$i] = $false }
        Save-Choices $states $c.preset
        $now = Get-OptionStates
        foreach ($k in $states.Keys) { if ($states[$k] -ne $now[$k]) { throw "$($c.name): option $k was saved as $($now[$k]), wanted $($states[$k])" } }
    } else { Save-Choices (Get-OptionStates) (Get-PresetId) }
    if (Test-Path -LiteralPath $CustomDir) { Remove-Item -LiteralPath $CustomDir -Recurse -Force }
    Write-Tomls (Get-OptionStates)
    $dir = Join-Path $Out $c.name
    New-Item -ItemType Directory -Force $dir | Out-Null
    Copy-Item -LiteralPath $IniPath, $TomlPath, $LogsTomlPath $dir
    $p = Join-Path $CustomDir "params\$GameParamRel"
    if (Test-Path -LiteralPath $p) { Copy-Item -LiteralPath $p (Join-Path $dir 'gameparam.dcx') }
    $states = Get-OptionStates
    [IO.File]::WriteAllText((Join-Path $dir 'states.json'), ($states | ConvertTo-Json), $Utf8NoBom)
}
[IO.File]::WriteAllText($IniPath, $clean, $Utf8NoBom)
if (Test-Path -LiteralPath $CustomDir) { Remove-Item -LiteralPath $CustomDir -Recurse -Force }
