# Chapter 7's game server, tested end to end on Windows with Docker Desktop.
# From the repository's folder:
#
#   powershell -ExecutionPolicy Bypass -File server\test_ch07.ps1
#
# About 10 minutes. Every step prints PASS or FAIL, and a summary at the end.
# It starts with the chapter's own command, try 7, and ends with it again, so
# it leaves lake_server/ as the chapter's reference run made it, and
# server/config/v2.json as it found it. Test players go to lake_smoke/.

$ErrorActionPreference = "Continue"
Set-Location (Split-Path $PSScriptRoot -Parent)
$results = [System.Collections.Generic.List[object]]::new()
$clock = [System.Diagnostics.Stopwatch]::StartNew()

function Step($name) { Write-Host "`n=== $name ===" -ForegroundColor Cyan }
function Check($name, [bool]$ok, $detail = "") {
    $results.Add([pscustomobject]@{ Check = $name; Result = $(if ($ok) { "PASS" } else { "FAIL" }) })
    if ($ok) { Write-Host "PASS  $name" -ForegroundColor Green }
    else { Write-Host "FAIL  $name  $detail" -ForegroundColor Red }
}
function Compose {
    $script:last = @(docker compose @args | ForEach-Object { Write-Host $_; $_ })
    $script:code = $LASTEXITCODE
}
function Text { ($script:last | Out-String) }
function Run-Json {
    if (Test-Path "out\try\ch07\server.json") { Get-Content "out\try\ch07\server.json" -Raw | ConvertFrom-Json }
    else { [pscustomobject]@{} }                          # no run, no numbers: every check fails
}
function Try7 {
    Remove-Item -Force "out\try\ch07\server.json" -ErrorAction SilentlyContinue   # never grade an old run
    Compose run --rm -T try 7 @args
}

# Docker Desktop has to be running before anything else can.
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker isn't running. Start Docker Desktop, wait for it to say it's running, and try again." -ForegroundColor Red
    exit 1
}

# ---------------------------------------------------------------- 0. build
Step "0. Build the tools image (cached if nothing changed)"
Compose build sim
Check "tools image builds" ($code -eq 0)

# ---------------------------------------------------------------- 1. the chapter's run
Step "1. try 7 --flood (about 2 minutes): the chapter's numbers"
$t = [System.Diagnostics.Stopwatch]::StartNew()
Try7 --flood
Check "try 7 --flood finishes" ($code -eq 0)
Write-Host ("  it took {0:N0} s (aim: under 5 minutes)" -f $t.Elapsed.TotalSeconds)
$runs = @(Run-Json)
$r = $runs[0]
$expect = [ordered]@{
    "calls"                         = @($r.calls, 34544)
    "client events sent"            = @($r.events_sent, 328520)
    "duplicates dropped"            = @($r.stats.collector.duplicate, 2606)
    "refused after deletion"        = @($r.stats.collector.no_consent, 2793)
    "deletion requests"             = @($r.deletion_requests, 2)
    "purchases"                     = @($r.revenue_at_end.purchases, 267)
    "gross revenue"                 = @($r.lake.gross_usd, 1625.33)
    "net revenue"                   = @($r.lake.net_usd, 1521.49)
    "graded installs"               = @($r.grade.graded, 948)
    "coins agree"                   = @($r.grade.coins_match, 948)
    "lives agree"                   = @($r.grade.lives_match, 948)
    "tangled installs"              = @($r.grade.tangled, 50)
    "deleted installs"              = @($r.grade.deleted, 2)
    "control exposures"             = @($r.lake.exposures.control, 41)
    "treatment exposures"           = @($r.lake.exposures.treatment, 26)
    "flood events sent"             = @($r.flood.sent, 18003)
    "flood events accepted"         = @($r.flood.stats.collector.accepted, 50)
    "flood events over budget"      = @($r.flood.stats.collector.over_budget, 17950)
    "flood events rejected"         = @($r.flood.stats.collector.rejected, 3)
    "flood alerts"                  = @($(if ($r.flood) { @($r.flood.stats.alerts).Count } else { $null }), 1)
}
foreach ($k in $expect.Keys) {
    $got, $want = $expect[$k]
    Check "$k = $want" ($got -eq $want) "got $got"
}
# ---------------------------------------------------------------- 2. in-process
Step "2. In-process route checks (server/check.py)"
Compose run --rm -T python server/check.py
Check "server/check.py passes" (($code -eq 0) -and ((Text) -match "Server checks passed"))

# ---------------------------------------------------------------- 3. own server over HTTP
Step "3. End to end over HTTP, against a fresh server of its own"
Compose run --rm -T python server/smoke_http.py
Check "smoke_http.py: 54 of 54 on its own server" (($code -eq 0) -and ((Text) -match "54 of 54 checks passed"))

# ---------------------------------------------------------------- 4. the Docker service
Step "4. The Docker server service: HTTP, restart, and flush on stop"
docker rm -f gdb-smoke 2>$null | Out-Null
if (Test-Path lake_smoke) { Remove-Item -Recurse -Force lake_smoke }
docker compose run -d --service-ports --name gdb-smoke server --lake lake_smoke | Out-Host
Check "server service starts" ($LASTEXITCODE -eq 0)

Compose run --rm -T python server/smoke_http.py --url http://host.docker.internal:8081
Check "smoke_http.py: 54 of 54 against the service" (($code -eq 0) -and ((Text) -match "54 of 54 checks passed"))

docker stop -t 30 gdb-smoke | Out-Null                     # SIGTERM: the server should flush
docker start gdb-smoke | Out-Null                          # same state, same lake
Compose run --rm -T python server/smoke_http.py --url http://host.docker.internal:8081
Check "smoke_http.py: 54 of 54 again after a restart" (($code -eq 0) -and ((Text) -match "54 of 54 checks passed"))
docker stop -t 30 gdb-smoke | Out-Null
$logs = docker logs gdb-smoke 2>&1 | Out-String
Check "the server flushed on both stops" (([regex]::Matches($logs, "Flushed and stopped")).Count -eq 2) $logs
docker rm gdb-smoke | Out-Null

Check "the service wrote events to lake_smoke\bronze" (Test-Path "lake_smoke\bronze\level_end")
Compose run --rm -T python events/validate.py lake_smoke
Check "lake_smoke meets every contract" ((Text) -match "No problems found")

# ---------------------------------------------------------------- 5. the Try it exercise
Step "5. The Try it: the level 12 test at 25% of players in each group (about 2 minutes)"
$config = "server\config\v2.json"
$original = [IO.File]::ReadAllBytes((Resolve-Path $config))
try {
    $text = [Text.Encoding]::UTF8.GetString($original)
    $changed = $text -replace '\["treatment", 10\], \["control", 10\]', '["treatment", 25], ["control", 25]'
    Check "config edited to 25% and 25%" ($changed -ne $text)
    [IO.File]::WriteAllText((Resolve-Path $config), $changed)
    Try7
    $r = Run-Json
    $exposed = $r.lake.exposures.control + $r.lake.exposures.treatment
    Write-Host "  exposures at 25%: control $($r.lake.exposures.control), treatment $($r.lake.exposures.treatment)"
    Check "more players exposed than the 67 at 10%" ($exposed -gt 67) "got $exposed"
    Check "the ledger's grade doesn't move: 948 of 948" (($r.grade.coins_match -eq 948) -and ($r.grade.lives_match -eq 948) -and ($r.grade.graded -eq 948))
}
finally {
    [IO.File]::WriteAllBytes((Join-Path (Get-Location) $config), $original)
}
Check "config restored" ([Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path $config))) -eq
    [Convert]::ToBase64String($original))

# ---------------------------------------------------------------- 6. try 7 again
Step "6. try 7 --flood again (about 2 minutes): the same results as the first run"
$t = [System.Diagnostics.Stopwatch]::StartNew()
Try7 --flood
Check "try 7 --flood run 2 finishes" ($code -eq 0)
Write-Host ("  run 2 took {0:N0} s" -f $t.Elapsed.TotalSeconds)
$runs += Run-Json
$a = $runs[0] | Select-Object * -ExcludeProperty seconds | ConvertTo-Json -Depth 8 -Compress
$b = $runs[1] | Select-Object * -ExcludeProperty seconds | ConvertTo-Json -Depth 8 -Compress
$a = $a -replace '"seconds":[0-9.]+', ''
$b = $b -replace '"seconds":[0-9.]+', ''
Check "the two runs give identical results" ($a -eq $b)

# ---------------------------------------------------------------- 7. downstream chapters
Step "7. Chapters 8 and 9 on the server's lake"
Compose run --rm -T python events/validate.py lake_server
Check "lake_server meets every contract" ((Text) -match "No problems found")
Compose run --rm -T python code/ch08/pipeline.py lake_server
Check "Chapter 8's pipeline runs on lake_server" ($code -eq 0)
Compose run --rm -T python code/ch09/metrics.py lake_server
Check "Chapter 9's metrics run on lake_server" ($code -eq 0)

# ---------------------------------------------------------------- summary
Write-Host "`n=== Summary ===" -ForegroundColor Cyan
$results | Format-Table -AutoSize | Out-Host
$failed = @($results | Where-Object Result -eq "FAIL").Count
Write-Host ("{0} of {1} checks passed in {2:N1} minutes." -f ($results.Count - $failed), $results.Count, $clock.Elapsed.TotalMinutes) `
    -ForegroundColor $(if ($failed) { "Red" } else { "Green" })
exit [int]($failed -gt 0)
