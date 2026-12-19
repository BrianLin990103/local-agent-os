$ErrorActionPreference = 'Stop'
Write-Host 'Starting Local Agent OS at http://127.0.0.1:8765' -ForegroundColor Green
Start-Process 'http://127.0.0.1:8765'
py server.py
