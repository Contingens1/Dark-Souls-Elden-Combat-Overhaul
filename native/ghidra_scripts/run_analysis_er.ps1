# Import + analysis of eldenring.exe (ER, read-only copy path) in project ER; Arxan block removed by LightAnalysisER.
# Result: project work\ghidra\proj\ER; log work\ghidra\out_er\headless.log
param([string]$Heap = '48G', [int]$TimeoutSec = 28800)
$jdk = 'C:\Users\nemos\workspace\toolsy\jdk25\jdk-25'
$env:JAVA_HOME = $jdk
$env:PATH = "$jdk\bin;$env:PATH"
$env:GHIDRA_HEADLESS_MAXMEM = $Heap
$env:JAVA_TOOL_OPTIONS = '-Duser.name=nemos'
$env:GHIDRA_HEADLESS_JAVA_OPTIONS = '-Dapplication.settingsdir=G:\Projekty\workspace\ds1-elden-port\work\ghidra\settings'
$root = Split-Path (Split-Path $PSScriptRoot)
$p = "$root\work\ghidra"
New-Item -ItemType Directory -Force "$p\proj", "$p\out_er" | Out-Null
& 'C:\Users\nemos\workspace\toolsy\ghidra\ghidra_12.2_PUBLIC\support\analyzeHeadless.bat' `
    "$p\proj" ER -import 'F:\SteamLibrary\steamapps\common\ELDEN RING\Game\eldenring.exe' `
    -overwrite -scriptPath $PSScriptRoot -preScript LightAnalysisER.java `
    -analysisTimeoutPerFile $TimeoutSec -log "$p\out_er\headless.log" 2>&1 | Select-String -Pattern 'ERROR|REPORT|usuwam|Import|Analysis'
