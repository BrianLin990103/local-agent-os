$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'Local Agent OS.lnk'
if (Test-Path $shortcutPath) { Remove-Item $shortcutPath -Force; Write-Host 'Local Agent OS desktop shortcut removed.' } else { Write-Host 'Shortcut not found.' }
