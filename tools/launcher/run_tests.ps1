# All tests of a finished package, side by side: test_installer.ps1 (three parts), test_package.py (two halves), test_start.py, test_catalog.ps1 and test_keys.ps1.
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\launcher\run_tests.ps1 -Zip <package.zip> [-PrevZip <0.5.12.zip>] -ModEngine2 <folder> -SfDir <SoulsFormats folder>
param([string]$Zip, [string]$PrevZip = '', [string]$ModEngine2, [string]$SfDir)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $ModEngine2)) { throw "Mod Engine 2 for the tests not found: $ModEngine2" }
$here = $PSScriptRoot
$work = Join-Path ([IO.Path]::GetTempPath()) ('er_launcher_tests_' + [Guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory $work | Out-Null
try {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($Zip, "$work\new")
    $new = (Get-ChildItem -LiteralPath "$work\new" -Directory)[0].FullName
    $old = ''
    if ($PrevZip) { [IO.Compression.ZipFile]::ExtractToDirectory($PrevZip, "$work\old"); $old = (Get-ChildItem -LiteralPath "$work\old" -Directory)[0].FullName }
    $jobs = [ordered]@{}
    $start = { param($id, $exe, $list) $p = Start-Process $exe -ArgumentList $list -NoNewWindow -PassThru -RedirectStandardOutput "$work\$id.txt" -RedirectStandardError "$work\$id.err"; $null = $p.Handle; $jobs[$id] = $p }
    $ps = "-NoProfile -ExecutionPolicy Bypass -File `"$here\test_installer.ps1`" -Zip `"$Zip`" -ModEngine2 `"$ModEngine2`""
    & $start 'window' 'powershell' "$ps -Part window"
    & $start 'update' 'powershell' "$ps -Part update"
    & $start 'catalog' 'powershell' "-NoProfile -ExecutionPolicy Bypass -File `"$here\test_catalog.ps1`" -Pkg `"$new`""
    & $start 'jump_keys' 'powershell' "-NoProfile -ExecutionPolicy Bypass -File `"$here\test_keys.ps1`" -Pkg `"$new`""
    & $start 'start' 'python' "-B `"$here\test_start.py`" --pkg `"$new`" --work `"$work\w0`""
    $py = "-B `"$here\test_package.py`" --pkg `"$new`" --sf-dir `"$SfDir`""
    & $start 'choices' 'python' "$py --work `"$work\w1`" --only `"^(?!old_)`""
    # the older package with one folder of all bosses is the reference for Normal and Easy
    if ($old -and (Test-Path -LiteralPath "$old\files\bosses\chr")) { & $start 'same_as_before' 'python' "$py --old `"$old`" --work `"$work\w2`" --only `"^old_`"" }
    if ($PrevZip) {
        & $start 'previous' 'powershell' "$ps -Part previous -PrevZip `"$PrevZip`" -Rounds `"untouched changed`""
        & $start 'previous2' 'powershell' "$ps -Part previous -PrevZip `"$PrevZip`" -Rounds `"easy no_bonfire`""
    } else { 'Update from the previous release: no older ZIP - skipped' }
    $bad = @()
    foreach ($id in $jobs.Keys) {
        $jobs[$id].WaitForExit()
        "--- $id"
        Get-Content -LiteralPath "$work\$id.txt" -Encoding UTF8 | Where-Object { $_ }
        if ($jobs[$id].ExitCode -ne 0) { $bad += $id; Get-Content -LiteralPath "$work\$id.err" }
    }
    if ($bad.Count) { throw "Tests failed: $($bad -join ', ')" }
    'All tests of the package: OK'
} finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
