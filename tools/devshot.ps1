# Both screens of the Retroid Pocket Duo over adb, as PNGs in ..\..\Renders\<Dir>\ (game art: never into chat).
#   powershell -File tools\devshot.ps1 NAME [DIR]   -> NAME-top.png, NAME-bottom.png
# The ids are the displays' physical ids (dumpsys display: uniqueId "local:..."). screencap goes to a file on the
# device and is pulled: PowerShell's pipe corrupts a PNG.
param([string]$Name = "shot", [string]$Dir = "Device 0.1", [string]$Serial = "4fec05c6")
$adb = "C:\platform-tools\adb.exe"
$out = Join-Path $PSScriptRoot "..\..\Renders\$Dir"
New-Item -ItemType Directory -Force $out | Out-Null
$ids = [ordered]@{ top = "4630947039571902866"; bottom = "4630946671160541331" }
foreach ($k in $ids.Keys) {
    & $adb -s $Serial shell "screencap -p -d $($ids[$k]) /sdcard/wl2_shot.png" | Out-Null
    & $adb -s $Serial pull /sdcard/wl2_shot.png (Join-Path $out "$Name-$k.png") | Out-Null
    (Resolve-Path (Join-Path $out "$Name-$k.png")).Path
}
& $adb -s $Serial shell rm /sdcard/wl2_shot.png
