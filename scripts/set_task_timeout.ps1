# Full auto publication (Python + Next + GH + CF) takes ~40 minutes.
# Windows' old 5-minute execution limit killed the publishing task mid-build.
$task = Get-ScheduledTask -TaskName 'matlas-lottery'
$settings = $task.Settings
$settings.ExecutionTimeLimit = 'PT2H'
Set-ScheduledTask -TaskName 'matlas-lottery' -Settings $settings | Out-Null
Write-Output ("matlas-lottery ExecutionTimeLimit = " + (Get-ScheduledTask -TaskName 'matlas-lottery').Settings.ExecutionTimeLimit)
