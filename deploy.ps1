# deploy.ps1 - push the GiftLedger v2 files to the Fly Sprite and restart the service.
# Run: powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy.ps1
$ErrorActionPreference = "Stop"
$fly  = Join-Path $env:USERPROFILE ".fly\bin\flyctl.exe"
$proj = $PSScriptRoot
$base = "https://giftledger-casol.sprites.app"

& $fly sprites exec -o personal -s giftledger -- mkdir -p /home/sprite/giftledger/data
foreach ($f in "agent.py", "ledger.py", "ui.py", "fx_client.py", "wisdom.py") {
    & $fly sprites file push -o personal -s giftledger -p (Join-Path $proj $f) "/home/sprite/giftledger/$f" | Out-Null
}
& $fly sprites services restart -o personal -s giftledger http
Start-Sleep -Seconds 3

"--- healthz ---"
curl.exe -sS -m 60 "$base/healthz"
"`n--- status ---"
curl.exe -sS -m 60 "$base/api/status"
"`n--- run ---"
curl.exe -sS -m 90 -X POST "$base/api/run"
"`n"
