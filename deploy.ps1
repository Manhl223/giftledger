# deploy.ps1 - push the GiftLedger runtime files to the Fly Sprite and restart the service.
# Run: powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy.ps1
$ErrorActionPreference = "Stop"
$fly  = Join-Path $env:USERPROFILE ".fly\bin\flyctl.exe"
$base = "https://giftledger-casol.sprites.app"

function Fly {
    & $fly @args
    if ($LASTEXITCODE) { throw "flyctl failed: $args" }
}

Fly sprites exec -o personal -s giftledger -- mkdir -p /home/sprite/giftledger/data
foreach ($f in "agent.py", "ledger.py", "ui.py", "fx_client.py", "wisdom.py") {
    Fly sprites file push -o personal -s giftledger -p (Join-Path $PSScriptRoot $f) "/home/sprite/giftledger/$f"
}
Fly sprites services restart -o personal -s giftledger http

$ok = $false
for ($i = 0; $i -lt 30 -and -not $ok; $i++) {
    try { $ok = (iwr -UseBasicParsing "$base/healthz" -TimeoutSec 5).Content.Trim() -eq "ok" } catch { }
    if (-not $ok) { Start-Sleep -Seconds 2 }
}
if (-not $ok) { throw "healthz failed" }

$s = (iwr -UseBasicParsing "$base/api/status" -TimeoutSec 60).Content | ConvertFrom-Json
if ($s.agent -ne "GiftLedger") { throw "status check failed" }
$r = (iwr -UseBasicParsing -Method Post "$base/api/run" -TimeoutSec 90).Content | ConvertFrom-Json
if (-not $r.ok) { throw "run failed: $($r.error)" }
"healthz=ok status=ok run=ok"
