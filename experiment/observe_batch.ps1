# Run in a separate PowerShell before batch_pipeline.py. Capture short-lived process starts too.
$ErrorActionPreference='Stop'
$batch = Join-Path $PSScriptRoot 'batch-native'
New-Item -ItemType Directory -Force -Path $batch | Out-Null
$log = Join-Path $batch 'process-events.jsonl'
$src = 'swarm-process-start'
$query = "SELECT * FROM Win32_ProcessStartTrace WHERE ProcessName LIKE 'wsl%' OR ProcessName LIKE 'vmmem%' OR ProcessName LIKE 'blender%' OR ProcessName='strata.exe' OR ProcessName='bash.exe'"
Register-CimIndicationEvent -Query $query -SourceIdentifier $src | Out-Null
@{time=[datetime]::UtcNow.ToString("o");event="watch"} | ConvertTo-Json -Compress | Add-Content -Encoding utf8 $log
try {
    while (!(Test-Path (Join-Path $batch 'closed.json'))) {
        $eventReceived = Wait-Event -SourceIdentifier $src -Timeout 5
        if ($eventReceived) {
            $p = $eventReceived.SourceEventArgs.NewEvent
            @{time=[DateTime]::FromFileTimeUtc([long]$p.TIME_CREATED).ToString("o");event=$p.ProcessName;pid=$p.ProcessID;parent=$p.ParentProcessID} | ConvertTo-Json -Compress | Add-Content -Encoding utf8 $log
            Remove-Event -EventIdentifier $eventReceived.EventIdentifier
        }
    }
} finally {
    Unregister-Event -SourceIdentifier $src
    @{time=[datetime]::UtcNow.ToString("o");event="stop"} | ConvertTo-Json -Compress | Add-Content -Encoding utf8 $log
}
