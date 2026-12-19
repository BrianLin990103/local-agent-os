$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw 'Python launcher (py.exe) is required.' }
$dist = Join-Path $root 'runtime-dist'
$work = Join-Path $root 'build\runtime'
$spec = Join-Path $root 'build\spec'
Remove-Item $dist -Recurse -Force -ErrorAction SilentlyContinue
py -m PyInstaller --noconfirm --clean --onefile --name local-agent-runtime --distpath $dist --workpath $work --specpath $spec --add-data "$root\index.html;." --add-data "$root\styles.css;." --add-data "$root\app.js;." "$root\server.py"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
$runtime = Join-Path $dist 'local-agent-runtime.exe'
if (-not (Test-Path $runtime)) { throw 'Runtime executable was not created.' }
Write-Host "Runtime build complete: $runtime" -ForegroundColor Green
