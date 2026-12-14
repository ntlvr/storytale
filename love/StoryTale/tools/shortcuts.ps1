$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$wsh = New-Object -ComObject WScript.Shell
foreach ($name in 'StoryTale','StoryTale Dev') {
    $target = Join-Path $root ($name.Replace(' ','')+'.exe')
    $path = Join-Path $desktop ($name+'.lnk')
    $stage = Join-Path $root ("builds/"+$name+".lnk")
    if (Test-Path -LiteralPath $path) {
        Copy-Item -LiteralPath $path -Destination $stage -Force
        if ($wsh.CreateShortcut($stage).TargetPath -ne $target) { throw "Shortcut already in use: $path" }
    }
    $link = $wsh.CreateShortcut($stage)
    $link.TargetPath = (Resolve-Path -LiteralPath $target).Path
    $link.WorkingDirectory = $root
    $link.IconLocation = "$target,0"
    $link.Arguments = if ($name -eq 'StoryTale Dev') { '"' + (Join-Path $root 'room') + '"' } else { '' }
    $link.Save()
    Copy-Item -LiteralPath $stage -Destination $path -Force
    if ((Get-FileHash -LiteralPath $path).Hash -ne (Get-FileHash -LiteralPath $stage).Hash) { throw "Copy failed" }
    Remove-Item -LiteralPath $stage
    Write-Output $path
}
