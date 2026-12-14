param(
    [Parameter(Mandatory)]
    [string]$Executable
)

$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path -LiteralPath $Executable).Path
$scratch = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $scratch | Out-Null

function Invoke-DoctorJson {
    $output = & $exe @args
    if ($LASTEXITCODE -ne 0) {
        throw "InfraDoctor exited with code $LASTEXITCODE."
    }
    return ($output -join "`n") | ConvertFrom-Json
}

Push-Location -LiteralPath $scratch
try {
    $labs = @(Invoke-DoctorJson labs)
    if ($labs.Count -lt 1 -or $labs[0].source -ne 'simulation') {
        throw 'Bundled scenarios are missing.'
    }
    $event = '{"timestamp":"2026-12-14T12:00:00Z","host":"fixture","severity":"WARNING","message":"interface down"}'
    [IO.File]::WriteAllText((Join-Path $scratch 'events.jsonl'), $event)
    $report = Invoke-DoctorJson logs events.jsonl
    if ($report.event_count -ne 1 -or $report.events[0].category -ne 'INTERFACE_DOWN') {
        throw 'Incident log classification failed.'
    }
    $entry = Invoke-DoctorJson incidents --db incidents.db record events.jsonl
    $null = Invoke-DoctorJson incidents --db incidents.db set-status $entry.id INVESTIGATING
    $saved = Invoke-DoctorJson incidents --db incidents.db show $entry.id
    if ($saved.status -ne 'INVESTIGATING' -or $saved.history.Count -ne 1) {
        throw 'Bundled SQLite storage failed.'
    }
    Write-Output 'PASS: bundled scenarios, log classification and SQLite.'
} finally {
    Pop-Location
    Remove-Item -LiteralPath (Join-Path $scratch 'events.jsonl') -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $scratch 'incidents.db') -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $scratch -ErrorAction SilentlyContinue
}
