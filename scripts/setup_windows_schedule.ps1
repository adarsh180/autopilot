# Registers a daily Windows Task Scheduler job at 5:25 PM IST so your video finishes rendering
# and publishes right by 6:00 PM IST (optional alternative to GitHub Actions).
param(
    [string]$ProjectDir = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$TaskName = "DailySocialVideoBot_6PM_IST",
    [string]$TriggerTime = "17:25"
)

$PythonExe = Join-Path $ProjectDir ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}

$Action = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "main.py --wait-until-ist" `
    -WorkingDirectory $ProjectDir

$Trigger = New-ScheduledTaskTrigger -Daily -At $TriggerTime
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "Renders and publishes daily US+India Shorts/Reels by 6:00 PM IST" `
    -Force

Write-Host "Scheduled task '$TaskName' created! Runs daily at $TriggerTime IST and publishes at 18:00 IST."
