# Creates "Photos" shortcuts on the Desktop and in the Start Menu.
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$shell = New-Object -ComObject WScript.Shell
$targets = @(
    [Environment]::GetFolderPath('Desktop'),
    (Join-Path ([Environment]::GetFolderPath('Programs')) '')
)
foreach ($dir in $targets) {
    $lnk = $shell.CreateShortcut((Join-Path $dir 'Photos.lnk'))
    $lnk.TargetPath = Join-Path $root '.venv\Scripts\pythonw.exe'
    $lnk.Arguments = '-m app.desktop'
    $lnk.WorkingDirectory = $root
    $lnk.IconLocation = (Join-Path $root 'app\photos.ico') + ',0'
    $lnk.Description = 'Browse and organize your photos'
    $lnk.Save()
    Write-Host "Created $($lnk.FullName)"
}
