# Creates a "Farm Bot" shortcut on the desktop that opens the bot window (no console).
$root = $PSScriptRoot
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path $desktop 'Farm Bot.lnk'))
$link.TargetPath = Join-Path $root '.venv\Scripts\farm-merge-valet-gui.exe'
$link.WorkingDirectory = $root
$link.IconLocation = (Join-Path $root 'farm-bot.ico') + ',0'
$link.Description = 'Farm Merge Valley bot'
$link.Save()
Write-Output ('Shortcut created: ' + (Join-Path $desktop 'Farm Bot.lnk'))
