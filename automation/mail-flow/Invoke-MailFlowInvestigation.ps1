#Requires -Version 7.2
<#
.SYNOPSIS
Collect bounded Exchange Online message trace evidence and create an incident report.
.DESCRIPTION
Read-only collection, not automatic remediation. Fixture mode is offline. Live mode
requires ExchangeOnlineManagement and an explicitly matched tenant connection.
Creates a unique run directory containing report.json, messages.csv, report.html,
handoff.md and events.jsonl. No credentials, subjects, bodies or IPs are exported.
.EXAMPLE
./Invoke-MailFlowInvestigation.ps1 -Mode Fixture -OutputDirectory ./reports
.EXAMPLE
./Invoke-MailFlowInvestigation.ps1 -Mode Live -ExpectedTenantId '00000000-0000-0000-0000-000000000001' -RecipientAddress 'user@example.com' -StartUtc '2026-12-01T00:00:00Z' -EndUtc '2026-12-02T00:00:00Z'
.NOTES
Version 0.1.0. Apache-2.0. Fixture and mocked-adapter tested; live tenant not verified.
Output contains diagnostic identifiers: store it in an access-controlled location.
#>
[CmdletBinding()]
param(
    [ValidateSet('Fixture','Live')][string]$Mode = 'Fixture',
    [string]$FixturePath = (Join-Path $PSScriptRoot 'fixtures/rejected.json'),
    [string]$OutputDirectory = (Join-Path (Get-Location) 'reports'),
    [ValidatePattern('^[^\s@]+@[^\s@]+\.[^\s@]+$')][string]$RecipientAddress,
    [ValidatePattern('^[^\s@]+@[^\s@]+\.[^\s@]+$')][string]$SenderAddress,
    [string]$StartUtc,
    [string]$EndUtc,
    [ValidateRange(1,5000)][int]$ResultLimit = 1000,
    [ValidateRange(1,4)][int]$MaxAttempts = 3,
    [ValidateSet('ExistingSession','Interactive','ManagedIdentity','Certificate')][string]$Authentication = 'ExistingSession',
    [string]$ExpectedTenantId,
    [string]$Organization,
    [string]$AppId,
    [string]$CertificateThumbprint
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$version = '0.1.0'
$ownsConnection = $false
$runId = [guid]::NewGuid().ToString('N')
$runDirectory = $null
$exitCode = 0
$records = @()
$collection = 'Failed'
$failureCode = $null
$attempts = 0

function Convert-Utc([string]$Value) {
    if ($Value -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$') { throw 'Use an explicit UTC timestamp ending in Z.' }
    return [DateTimeOffset]::Parse($Value, [Globalization.CultureInfo]::InvariantCulture).UtcDateTime
}
function Write-Event([string]$Event, [hashtable]$Details = @{}) {
    $entry = @{timeUtc=[DateTime]::UtcNow.ToString('o'); event=$Event; runId=$runId; details=$Details}
    Add-Content -LiteralPath (Join-Path $runDirectory 'events.jsonl') -Value ($entry | ConvertTo-Json -Compress -Depth 5) -Encoding utf8
}
function Get-Field($Object, [string]$Name) {
    if ($Object -is [System.Collections.IDictionary]) { return $Object[$Name] }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -ne $property) { return $property.Value }
    return $null
}
function Escape-Html($Value) { return [Net.WebUtility]::HtmlEncode([string]$Value) }
function Protect-Csv($Value) {
    $valueText = [string]$Value
    if ($valueText -match '^[\s]*[=+@\-]' -or $valueText -match '^[\t\r\n]') { return "'" + $valueText }
    return $valueText
}

try {
    if ($Mode -eq 'Fixture') {
        $file = Get-Item -LiteralPath $FixturePath
        if ($file.Length -gt 1048576) { throw 'Fixture exceeds 1 MiB.' }
        $fixtureText = Get-Content -LiteralPath $FixturePath -Raw
        $fixture = $fixtureText | ConvertFrom-Json -AsHashtable -Depth 20
        if ($fixture.schemaVersion -ne 1 -or $fixture.records -isnot [array] -or $fixture.records.Count -gt 5000) { throw 'Invalid fixture structure.' }
        # Preserve ISO strings: newer PowerShell JSON readers auto-convert dates.
        $jsonDocument = [System.Text.Json.JsonDocument]::Parse($fixtureText)
        try {
            $StartUtc = $jsonDocument.RootElement.GetProperty('startUtc').GetString()
            $EndUtc = $jsonDocument.RootElement.GetProperty('endUtc').GetString()
        } finally { $jsonDocument.Dispose() }
    } else {
        if (-not $RecipientAddress -and -not $SenderAddress) { throw 'Live collection requires a sender or recipient filter.' }
        $tenantGuid = [guid]::Empty
        if (-not [guid]::TryParse($ExpectedTenantId, [ref]$tenantGuid) -or $tenantGuid -eq [guid]::Empty) { throw 'Live collection requires ExpectedTenantId.' }
        if (-not $StartUtc -or -not $EndUtc) { throw 'Live collection requires an explicit UTC interval.' }
    }
    $start = Convert-Utc $StartUtc
    $end = Convert-Utc $EndUtc
    if ($start -ge $end -or ($end - $start).TotalDays -gt 10) { throw 'The interval must be positive and at most 10 days.' }
    if ($Mode -eq 'Live' -and ($start -lt [DateTime]::UtcNow.AddDays(-90) -or $end -gt [DateTime]::UtcNow.AddMinutes(5))) { throw 'Live interval must fall within available retention and not in the future.' }
    if (-not (Test-Path -LiteralPath $OutputDirectory)) { New-Item -ItemType Directory -Path $OutputDirectory | Out-Null }
    $root = (Resolve-Path -LiteralPath $OutputDirectory).Path
    $runDirectory = Join-Path $root ('mail-flow-' + $runId)
    New-Item -ItemType Directory -Path $runDirectory | Out-Null
    Write-Event 'started' @{mode=$Mode; version=$version}
    if ($Mode -eq 'Live') {
        Import-Module ExchangeOnlineManagement -MinimumVersion 3.7.0 -ErrorAction Stop
        $connect = @{ShowBanner=$false; ErrorAction='Stop'; CommandName=@('Get-MessageTraceV2')}
        switch ($Authentication) {
            'Interactive' { Connect-ExchangeOnline @connect | Out-Null; $ownsConnection=$true }
            'ManagedIdentity' {
                if (-not $Organization) { throw 'ManagedIdentity requires Organization.' }
                Connect-ExchangeOnline @connect -ManagedIdentity -Organization $Organization | Out-Null
                $ownsConnection=$true
            }
            'Certificate' {
                if (-not $Organization -or -not $AppId -or -not $CertificateThumbprint) { throw 'Certificate authentication requires Organization, AppId and CertificateThumbprint.' }
                Connect-ExchangeOnline @connect -Organization $Organization -AppId $AppId -CertificateThumbprint $CertificateThumbprint | Out-Null
                $ownsConnection=$true
            }
        }
        $connections = @(Get-ConnectionInformation -ErrorAction Stop | Where-Object { [string]$_.State -eq 'Connected' })
        if ($connections.Count -ne 1 -or [string]$connections[0].TenantID -ne $tenantGuid.ToString()) { throw 'Tenant connection mismatch or ambiguous session. Use a dedicated PowerShell process.' }
        Get-Command Get-MessageTraceV2 -ErrorAction Stop | Out-Null
    }
    for ($attempt=1; $attempt -le $MaxAttempts; $attempt++) {
        $attempts = $attempt
        try {
            if ($Mode -eq 'Fixture') {
                if ($fixture.ContainsKey('simulateFailure') -and $fixture.simulateFailure) { throw 'Synthetic diagnostic permission_denied.' }
                $rawRecords = @($fixture.records)
            } else {
                $query = @{StartDate=$start; EndDate=$end; ResultSize=$ResultLimit; ErrorAction='Stop'}
                if ($RecipientAddress) { $query.RecipientAddress=$RecipientAddress }
                if ($SenderAddress) { $query.SenderAddress=$SenderAddress }
                $rawRecords = @(Get-MessageTraceV2 @query)
            }
            $normalized = foreach ($row in $rawRecords) {
                $rawReceived = Get-Field $row 'Received'
                $received = if ($rawReceived -is [DateTime]) {
                    if ($rawReceived.Kind -eq [DateTimeKind]::Unspecified) { [DateTime]::SpecifyKind($rawReceived,[DateTimeKind]::Utc) } else { $rawReceived.ToUniversalTime() }
                } else { [DateTimeOffset]::Parse([string]$rawReceived, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::AssumeUniversal).UtcDateTime }
                if ($received -lt $start -or $received -gt $end) { continue }
                $recipient = [string](Get-Field $row 'RecipientAddress')
                $sender = [string](Get-Field $row 'SenderAddress')
                if ($RecipientAddress -and $recipient -ne $RecipientAddress) { continue }
                if ($SenderAddress -and $sender -ne $SenderAddress) { continue }
                [pscustomobject]@{ReceivedUtc=$received.ToString('o'); Status=[string](Get-Field $row 'Status'); MessageTraceId=[string](Get-Field $row 'MessageTraceId'); SenderAddress=$sender; RecipientAddress=$recipient}
            }
            $records = @($normalized | Select-Object -First $ResultLimit)
            if ($rawRecords.Count -ge $ResultLimit) { $collection='Partial'; $exitCode=2 }
            elseif ($records.Count -eq 0) { $collection='Empty' }
            else { $collection='Complete' }
            Write-Event 'collection-finished' @{state=$collection; count=$records.Count; attempts=$attempt}
            break
        } catch {
            $retryable = $_.Exception.Message -match '429|503|throttl|temporarily unavailable'
            Write-Event 'collection-attempt-failed' @{attempt=$attempt; retryable=$retryable}
            if ($retryable -and $attempt -lt $MaxAttempts) { Start-Sleep -Seconds ([math]::Min(30,[math]::Pow(2,$attempt))); continue }
            throw
        }
    }
} catch {
    Write-Verbose ('Failure at script line {0}; exception type {1}.' -f $_.InvocationInfo.ScriptLineNumber,$_.Exception.GetType().Name)
    $exitCode=1
    $collection='Failed'
    $records=@()
    $failureCode = if ($_.Exception.Message -match 'permission|403|401|denied') {'permission_denied'} elseif ($_.Exception.Message -match 'Tenant connection') {'tenant_mismatch'} elseif ($_.Exception.Message -match '429|503|throttl') {'retry_exhausted'} else {'validation_or_collection_failed'}
    if ($runDirectory) { Write-Event 'failed' @{code=$failureCode} }
    Write-Warning ('Collection did not complete. Code: ' + $failureCode + '. No delivery conclusion is justified.')
} finally {
    if ($ownsConnection) {
        try { Disconnect-ExchangeOnline -Confirm:$false -ErrorAction Stop | Out-Null }
        catch { if ($runDirectory) { Write-Event 'disconnect-warning' } }
    }
}

if ($runDirectory) {
    try {
        $report = [ordered]@{schemaVersion=1; scriptVersion=$version; runId=$runId; mode=$Mode; collection=$collection; failureCode=$failureCode; startUtc=$StartUtc; endUtc=$EndUtc; limit=$ResultLimit; attempts=$attempts; resultCount=$records.Count; records=@($records); limitation='Trace evidence only. Does not establish a root cause, inspect on-premises hops, change configuration or verify resolution.'; nextSteps=@('Compare the NDR generating system and message ID with the trace sample.','For empty or partial results, narrow or correct the interval and filters.','Obtain relevant on-premises or receiving-system evidence before proposing changes.','Record approval, rollback and a follow-up delivery test outside this collector.')}
        $report | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $runDirectory 'report.json') -Encoding utf8
        if ($records.Count) {
            $records | ForEach-Object { [pscustomobject]@{ReceivedUtc=Protect-Csv $_.ReceivedUtc; Status=Protect-Csv $_.Status; MessageTraceId=Protect-Csv $_.MessageTraceId; SenderAddress=Protect-Csv $_.SenderAddress; RecipientAddress=Protect-Csv $_.RecipientAddress} } | Export-Csv -LiteralPath (Join-Path $runDirectory 'messages.csv') -NoTypeInformation -Encoding utf8
        } else { '"ReceivedUtc","Status","MessageTraceId","SenderAddress","RecipientAddress"' | Set-Content -LiteralPath (Join-Path $runDirectory 'messages.csv') -Encoding utf8 }
        $rows = ($records | ForEach-Object { '<tr><td>' + (Escape-Html $_.ReceivedUtc) + '</td><td>' + (Escape-Html $_.Status) + '</td><td>' + (Escape-Html $_.MessageTraceId) + '</td><td>' + (Escape-Html $_.SenderAddress) + '</td><td>' + (Escape-Html $_.RecipientAddress) + '</td></tr>' }) -join ''
        $html = '<!doctype html><html lang="en"><meta charset="utf-8"><title>Mail flow evidence</title><h1>Mail flow evidence</h1><p>Collection: ' + (Escape-Html $collection) + ' · Mode: ' + (Escape-Html $Mode) + '</p><p>' + (Escape-Html $report.limitation) + '</p><table><thead><tr><th>UTC</th><th>Status</th><th>Trace ID</th><th>Sender</th><th>Recipient</th></tr></thead><tbody>' + $rows + '</tbody></table></html>'
        $html | Set-Content -LiteralPath (Join-Path $runDirectory 'report.html') -Encoding utf8
        @("# Mail flow investigation handoff",'',"Mode: $Mode", "Collection: $collection", "Failure code: $failureCode", "UTC interval: $StartUtc to $EndUtc", "Records: $($records.Count)",'', $report.limitation, '', '## Next checks',($report.nextSteps | ForEach-Object { '- ' + $_ }), '', '## Verification','Record the approved change reference (if any), follow-up test time and evidence. A successful sample does not establish tenant-wide resolution.') | Set-Content -LiteralPath (Join-Path $runDirectory 'handoff.md') -Encoding utf8
        Write-Event 'reports-written' @{exitCode=$exitCode}
        Write-Output $runDirectory
    } catch { Write-Warning 'Report output failed. Treat this run as failed.'; $exitCode=1 }
}
exit $exitCode
