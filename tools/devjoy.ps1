# The Retroid Pocket Duo's built-in controller over adb (/dev/input/event8, "Retroid Pocket Controller"; the touch pad
# hides while it's connected). Check the focus first (dumpsys window | grep mCurrentFocus): these go to whatever has it.
#   powershell -File tools\devjoy.ps1 "ST 2 R:1500 R+A:400 B"
# Names: U D L R (d-pad), A B X Y, L1 R1 L2 R2, SE (select), ST (start), M (mode), BK (back). Join with + to hold them
# together; :ms sets the hold (default 120). A bare number waits that many seconds.
param([string]$Seq, [string]$Dev = "/dev/input/event8", [string]$Serial = "4fec05c6")
$adb = "C:\platform-tools\adb.exe"
$code = @{ U = 544; D = 545; L = 546; R = 547; A = 304; B = 305; X = 307; Y = 308; L1 = 310; R1 = 311; L2 = 312;
           R2 = 313; SE = 314; ST = 315; M = 316; BK = 158 }
foreach ($s in $Seq.Split(' ', [StringSplitOptions]::RemoveEmptyEntries)) {
    if ($s -match '^[0-9.]+$') { Start-Sleep -Milliseconds ([int]([double]$s * 1000)); continue }
    $names, $ms = $s.Split(':'); if (-not $ms) { $ms = 120 }
    $keys = $names.Split('+') | ForEach-Object { if (-not $code.ContainsKey($_)) { throw "unknown button $_" }; $code[$_] }
    $down = ($keys | ForEach-Object { "sendevent $Dev 1 $_ 1" }) -join '; '
    $up = ($keys | ForEach-Object { "sendevent $Dev 1 $_ 0" }) -join '; '
    & $adb -s $Serial shell "$down; sendevent $Dev 0 0 0; sleep $([double]$ms / 1000); $up; sendevent $Dev 0 0 0"
}
