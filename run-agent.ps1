$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$port = 8765
$health = $null
try { $health = Invoke-WebRequest -Uri "http://127.0.0.1:$port/api/status" -UseBasicParsing -TimeoutSec 1 } catch {}
if (-not $health) {
    Start-Process -FilePath "py.exe" -ArgumentList "server.py" -WorkingDirectory $root -WindowStyle Minimized
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 250
        try { $health = Invoke-WebRequest -Uri "http://127.0.0.1:$port/api/status" -UseBasicParsing -TimeoutSec 1; break } catch {}
    }
}
Start-Process "http://127.0.0.1:$port"
