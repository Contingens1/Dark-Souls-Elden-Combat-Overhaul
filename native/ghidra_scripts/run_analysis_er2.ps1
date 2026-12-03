# Drugi przebieg analizy eldenring.exe w istniejacym projekcie ER (bez nowego importu).
#   -Pass A : RTTI + Demangler + Switch Analysis (najpotrzebniejsze; spodziewane minuty do godzin)
#   -Pass B : reszta: Non-Returning, Data Reference, Create Address Tables, Stack, Call Convention ID,
#             Decompiler Parameter ID (godziny; Create Address Tables wywalil pamiec w pierwszej probie)
# Przed startem kopiuje projekt do work\ghidra\proj_backup\ER_przed_<Pass>_<czas>, bo przerwanie (OOM) moze zostawic
# blokade. Wyniki: log work\ghidra\out_er\pass_<Pass>.log i statystyki work\ghidra\out_er\stats_er_po_<Pass>.txt.
# Uruchamiaj przy wylaczonym serwerze llama (sterta 40G). Nie uruchamiaj rownolegle z innym procesem na projekcie ER.
# Przyklad:  powershell -File native\ghidra_scripts\run_analysis_er2.ps1 -Pass A
param(
    [Parameter(Mandatory = $true)][ValidateSet('A', 'B')][string]$Pass,
    [string]$Heap = '40G',
    [int]$TimeoutSec = 43200,
    [switch]$NoBackup
)
$jdk = 'C:\Users\nemos\workspace\toolsy\jdk25\jdk-25'
$env:JAVA_HOME = $jdk
$env:PATH = "$jdk\bin;$env:PATH"
$env:GHIDRA_HEADLESS_MAXMEM = $Heap
$env:JAVA_TOOL_OPTIONS = '-Duser.name=nemos'
$env:GHIDRA_HEADLESS_JAVA_OPTIONS = '-Dapplication.settingsdir=G:\Projekty\workspace\ds1-elden-port\work\ghidra\settings'
$root = Split-Path (Split-Path $PSScriptRoot)
$p = "$root\work\ghidra"
New-Item -ItemType Directory -Force "$p\out_er" | Out-Null

if (Get-Process java -ErrorAction SilentlyContinue) {
    Write-Warning 'Dziala proces java (Ghidra lub inny). Zakoncz go przed drugim przebiegiem; przerywam.'
    return
}
if (-not $NoBackup) {
    $stamp = Get-Date -Format 'yyyyMMdd_HHmm'
    $bk = "$p\proj_backup\ER_przed_${Pass}_$stamp"
    New-Item -ItemType Directory -Force $bk | Out-Null
    Copy-Item "$p\proj\ER.gpr", "$p\proj\ER.rep" -Destination $bk -Recurse -Force
    "Kopia projektu: $bk"
}
$log = "$p\out_er\pass_$Pass.log"
$stats = "$p\out_er\stats_er_po_$Pass.txt"
# Ostrzezen "pcode error ... non-existing memory" nie pokazujemy na ekranie (sa w logu): sa oczekiwane, bo
# LightAnalysisER.java usunal przy imporcie blok Arxan @ 0x144c16000, a czesc funkcji do niego skacze.
$warns = 0
$tick = Get-Date
& 'C:\Users\nemos\workspace\toolsy\ghidra\ghidra_12.2_PUBLIC\support\analyzeHeadless.bat' `
    "$p\proj" ER -process eldenring.exe `
    -scriptPath $PSScriptRoot -preScript EnableAnalyzersER.java $Pass `
    -postScript ProgramStats.java $stats `
    -analysisTimeoutPerFile $TimeoutSec -log $log 2>&1 | ForEach-Object {
        $line = "$_"
        if ($line -cmatch 'pcode error') { $warns++ }
        elseif ($line -cmatch '^ERROR|REPORT|wlaczono|pomijam|Analysis|OutOfMemory') { $line }
        if (((Get-Date) - $tick).TotalSeconds -ge 60) {
            "{0}  analiza trwa (nie przerywaj); ostrzezen dekompilatora, to nie bledy: {1}" -f (Get-Date -Format HH:mm:ss), $warns
            $tick = Get-Date
        }
    }
"Koniec (kod wyjscia $LASTEXITCODE, ostrzezen dekompilatora $warns). Log: $log; statystyki: $stats"
if (Test-Path $stats) { Get-Content $stats | Select-Object -Last 5 }
