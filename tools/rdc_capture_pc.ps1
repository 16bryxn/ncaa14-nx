# ncaa14-nx: one PC run of app/out/pc/renut.exe under RenderDoc (D:\ncaa14\tools\RenderDoc_1.46_64), with
# banjo_renderdoc_game_s asking for a capture at -At seconds of game time. As tools/run_pc.ps1 otherwise: its own log,
# muted, the window shown (Renut presents only with a swapchain). Stops only the renut.exe it started.
#   powershell -File tools/rdc_capture_pc.ps1 -At 112 -Seconds 130 -Name rdc1 [-Extra "--input_script=..."]
# -Backend d3d12 (the default): RenderDoc hooks D3D12 itself; its Vulkan capture needs its layer registered, which
# this portable copy is not (a system setting). The capture lands in app/out/pc/capturas/rdc (banjo_renderdoc.cpp); its name is printed at the end.
param([int]$At = 60, [int]$Seconds = 90, [string]$Name = "rdc", [string]$Extra = "",
      [string]$Backend = "d3d12", [string]$Game = "D:/ncaa14/game", [string]$RenderDoc = "D:\ncaa14\tools\RenderDoc_1.46_64\renderdoccmd.exe")
$root = Split-Path -Parent $PSScriptRoot
$dir = Join-Path $root "app\out\pc"
$exe = Join-Path $dir "renut.exe"
$logs = Join-Path $root "out\pc_runs\$Name"
New-Item -ItemType Directory -Force $logs | Out-Null
$log = Join-Path $logs "$Name.log"
Remove-Item $log -ErrorAction SilentlyContinue
$rdc = Join-Path $dir "capturas\rdc"
$before = @(Get-ChildItem $rdc -Filter *.rdc -ErrorAction SilentlyContinue | ForEach-Object FullName)
$gameArgs = @("--log_file=$log", "--audio_mute=true", "--window_start_minimized=false", "--fullscreen=false",
              "--game_data_root=$Game", "--user_data_root=$root/out/pc_user", "--log_file_writer=false",
              "--renut_gpu_backend=$Backend", "--banjo_renderdoc_game_s=$At") + @($Extra -split ' ' | Where-Object { $_ })
$started = Get-Date
$rd = Start-Process -FilePath $RenderDoc -ArgumentList (@("capture", "-d", "`"$dir`"", "`"$exe`"") + $gameArgs) `
      -WorkingDirectory $dir -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 5
$gamePid = @(Get-Process -Name renut -ErrorAction SilentlyContinue |
            Where-Object { $_.Path -eq $exe -and $_.StartTime -ge $started.AddSeconds(-1) } |
            ForEach-Object { $_.Id })[0]
if (-not $gamePid) { "renut.exe did not start under RenderDoc"; exit 1 }
"started pid $gamePid under RenderDoc"
$deadline = $started.AddSeconds($Seconds)
while ((Get-Date) -lt $deadline -and (Get-Process -Id $gamePid -ErrorAction SilentlyContinue)) { Start-Sleep -Seconds 2 }
if (Get-Process -Id $gamePid -ErrorAction SilentlyContinue) { Stop-Process -Id $gamePid -Force; "stopped pid $gamePid" }
if ($rd -and -not $rd.HasExited) { Stop-Process -Id $rd.Id -Force -ErrorAction SilentlyContinue }
$after = @(Get-ChildItem $rdc -Filter *.rdc -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.FullName })
if ($after.Count) { $after | ForEach-Object { "capture: $($_.FullName) ($([int]($_.Length / 1MB)) MB)" } } else { "no capture written" }
