# Catalogue of graphics mods made by others: logic without the window (used by CatalogPage.ps1). Nothing here downloads
# anything: the player takes an archive from Nexus Mods; this file finds it in Downloads, unpacks it into
# <package>\mods_user\<id> (Update.ps1 does not touch that folder) and finds the real mod folder and its DLLs inside.
# Windows PowerShell 5.1 (no ?., ??, ternary).
$ModsUserDir = Join-Path $PackageDir 'mods_user'

function Get-ModCatalog {
    $path = Join-Path $SetupDir 'mods_catalog.json'
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return @() }
    return @((Read-Json $path).mods)
}
function Get-DownloadsDir {
    try { $p = (New-Object -ComObject Shell.Application).Namespace('shell:Downloads').Self.Path; if ($p -and (Test-Path -LiteralPath $p)) { return $p } } catch {}
    return Join-Path $env:USERPROFILE 'Downloads'
}
# Newest archive (or unpacked folder) of a mod in Downloads. Names on Nexus: "<name>-<mod id>-<version>-<unix time>.zip".
function Find-ModArchive($entry, [string]$dir) {
    $rx = "-$($entry.nexus_id)-.*\d{9,}( ?\(\d+\))?(\.(zip|7z|rar))?$"
    return Get-ChildItem -LiteralPath $dir -Filter "*-$($entry.nexus_id)-*" -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match $rx -and ($_.PSIsContainer -or $Matches[3]) } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
}
# The mod folder inside a folder: the shortest path that ends with the marker file. Returns Ok, Root, Dlls, Message.
function Resolve-CatalogMod($entry, [string]$dir) {
    $r = [pscustomobject]@{ Ok = $false; Root = ''; Dlls = @(); Message = '' }
    $marker = ([string]$entry.marker).Replace('/', '\')
    $hit = Get-ChildItem -LiteralPath $dir -Filter (Split-Path -Leaf $marker) -File -Recurse -Depth 7 -ErrorAction SilentlyContinue | Sort-Object { $_.FullName.Length } |
        Where-Object { $_.FullName.EndsWith("\$marker", [StringComparison]::OrdinalIgnoreCase) } | Select-Object -First 1
    if (-not $hit) { $r.Message = T 'cat_not_this' $entry.name; return $r }
    $r.Root = $hit.FullName.Substring(0, $hit.FullName.Length - $marker.Length).TrimEnd('\')
    foreach ($d in @($entry.dlls)) {
        $p = Join-Path $r.Root ([string]$d).Replace('/', '\')
        if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { $r.Message = T 'cat_no_file' $d; return $r }
        $r.Dlls += $p
    }
    $r.Ok = $true
    return $r
}
# Which entry a line of the list of other mods belongs to ($null = none).
function Find-CatalogEntry($catalog, [string]$path) {
    foreach ($e in $catalog) {
        if ($path -like '*.dll') { if (@($e.dlls | Where-Object { $path.EndsWith("\$_", [StringComparison]::OrdinalIgnoreCase) }).Count) { return $e } }
        elseif (Test-Path -LiteralPath (Join-Path $path ([string]$e.marker).Replace('/', '\')) -PathType Leaf) { return $e }
    }
    return $null
}
# Unpacks into mods_user\<id>.new and only then takes the place of the older copy. Runs in the background (minutes for a big
# mod). tar.exe is a part of Windows 10 and 11; .7z and .rar need the one of Windows 11.
function Expand-ModArchive([string]$archive, [string]$id) {
    $dir = Join-Path $ModsUserDir $id
    $new = "$dir.new"
    if (Test-Path -LiteralPath $new) { Remove-Item -LiteralPath $new -Recurse -Force }
    [void][IO.Directory]::CreateDirectory($new)
    $tar = Join-Path $env:SystemRoot 'System32\tar.exe'
    $ok = $false
    if (Test-Path -LiteralPath $tar) {
        $p = New-Object Diagnostics.Process
        $p.StartInfo.FileName = $tar
        $p.StartInfo.Arguments = "-xf `"$(Get-PlainPath $archive)`" -C `"$(Get-PlainPath $new)`""   # tar cannot read letters from outside the code page
        $p.StartInfo.UseShellExecute = $false; $p.StartInfo.CreateNoWindow = $true
        [void]$p.Start(); $p.WaitForExit(); $ok = $p.ExitCode -eq 0
    }
    if (-not $ok -and $archive -like '*.zip') { Expand-Archive -LiteralPath $archive -DestinationPath $new -Force -ErrorAction Stop; $ok = $true }
    if (-not $ok) { Remove-Item -LiteralPath $new -Recurse -Force; return '' }
    if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
    Move-Item -LiteralPath $new -Destination $dir
    return $dir
}
