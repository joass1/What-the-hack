param([string]$Port="COM5",[int]$Baud=115200,[string]$Cmds="",[double]$Wait=1.5,[double]$Pre=0.5)
$p = New-Object System.IO.Ports.SerialPort $Port,$Baud,([System.IO.Ports.Parity]::None),8,([System.IO.Ports.StopBits]::One)
$p.NewLine = "`n"; $p.DtrEnable = $false; $p.RtsEnable = $false
try { $p.Open() } catch { Write-Output "OPEN FAILED: $($_.Exception.Message)"; exit 1 }
Start-Sleep -Milliseconds ([int]($Pre*1000))
$buf = $p.ReadExisting()
$list = @($Cmds -split ";" | Where-Object { $_.Trim() -ne "" })
foreach ($c in $list) { $p.Write("$c`n"); Start-Sleep -Milliseconds ([int]($Wait*1000)); $buf += $p.ReadExisting() }
if ($list.Count -eq 0) { Start-Sleep -Milliseconds ([int]($Wait*1000)); $buf += $p.ReadExisting() }
$p.Close()
Write-Output $buf
