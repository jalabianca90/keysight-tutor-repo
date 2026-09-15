$wscript = New-Object -ComObject WScript.Shell

$desktopPath = [System.IO.Path]::Combine([Environment]::GetFolderPath('Desktop'), 'KeySight Typing Tutor.lnk')
$sDesktop = $wscript.CreateShortcut($desktopPath)
$sDesktop.TargetPath = 'C:\Users\jalab\AppData\Local\Programs\Python\Python313\pythonw.exe'
$sDesktop.Arguments = 'C:\Users\jalab\keysight_tutor\main.py'
$sDesktop.WorkingDirectory = 'C:\Users\jalab\keysight_tutor'
$sDesktop.Description = 'KeySight: Visual Typing Tutor'
$sDesktop.Save()

$startMenuPath = [System.IO.Path]::Combine([Environment]::GetFolderPath('StartMenu'), 'Programs', 'KeySight Typing Tutor.lnk')
$sStart = $wscript.CreateShortcut($startMenuPath)
$sStart.TargetPath = 'C:\Users\jalab\AppData\Local\Programs\Python\Python313\pythonw.exe'
$sStart.Arguments = 'C:\Users\jalab\keysight_tutor\main.py'
$sStart.WorkingDirectory = 'C:\Users\jalab\keysight_tutor'
$sStart.Description = 'KeySight: Visual Typing Tutor'
$sStart.Save()

Write-Host "Shortcuts successfully created!"
