# Mail flow investigation executable pack

Version 0.1.0. Read-only Exchange Online evidence collection. No remediation is executed. This is a complete parameterized collector and report workflow, not a command snippet or a confirmed diagnosis. Validation: offline fixtures and mocked Exchange adapter; live tenant verification is pending.

## Requirements and scope

PowerShell 7.2+, an installed supported ExchangeOnlineManagement module (minimum 3.7.0 and `Get-MessageTraceV2` available), and Exchange permissions that allow message tracing. Module installation and tenant consent are administrator tasks; this script never installs modules or grants permissions. The collector covers Exchange Online trace data, not on-premises tracking, recipient-side logs or confidential message content.

Microsoft documents a maximum 10-day query interval and up to 90 days of trace history. A record cap may truncate results, so this script returns `Partial` and exit code 2 at the cap; narrow the interval before relying on coverage. [Message trace reference](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/get-messagetracev2?view=exchange-ps).

## Offline example

```powershell
./Invoke-MailFlowInvestigation.ps1 -Mode Fixture -OutputDirectory ./reports
```

This is the default mode. It does not load an Exchange module, authenticate or contact a tenant. The two supplied messages are invented. Fixture input is a test interface, not a production log-import or secret-redaction service.

## Interactive live collection

Start in a dedicated PowerShell process. Choose a sender or recipient and explicit UTC interval. The expected tenant ID is mandatory and must match the single connected Exchange session before tracing.

```powershell
./Invoke-MailFlowInvestigation.ps1 -Mode Live -Authentication Interactive `
  -ExpectedTenantId '<approved-tenant-guid>' `
  -RecipientAddress 'user@example.com' `
  -StartUtc '2026-12-01T00:00:00Z' -EndUtc '2026-12-02T00:00:00Z' `
  -OutputDirectory './private-reports'
```

Use `-Authentication ExistingSession` to reuse an already authorized session in a dedicated process. The script does not disconnect a session it did not create. Multiple connected sessions are rejected to avoid collecting from the wrong organization.

## Unattended collection

The script has no interactive prompts in certificate or managed-identity modes. An administrator must first configure and authorize the chosen identity and its least-privileged Exchange role assignments. Run identity and tenant prerequisites must be verified in a dedicated test environment before scheduling.

```powershell
# Azure Automation environment with an approved managed identity and module:
./Invoke-MailFlowInvestigation.ps1 -Mode Live -Authentication ManagedIdentity `
  -Organization 'tenant.onmicrosoft.com' -ExpectedTenantId '<approved-tenant-guid>' `
  -SenderAddress 'user@example.com' `
  -StartUtc $approvedStartUtc -EndUtc $approvedEndUtc -OutputDirectory $privateOutputPath

# A scheduled worker with access to its preinstalled certificate:
./Invoke-MailFlowInvestigation.ps1 -Mode Live -Authentication Certificate `
  -Organization 'tenant.onmicrosoft.com' -ExpectedTenantId '<approved-tenant-guid>' `
  -AppId '<approved-app-guid>' -CertificateThumbprint '<installed-certificate-thumbprint>' `
  -RecipientAddress 'user@example.com' `
  -StartUtc $approvedStartUtc -EndUtc $approvedEndUtc -OutputDirectory $privateOutputPath
```

These are execution paths, not a deployed Azure resource. Use a tested PowerShell runtime compatible with the module. Azure worker disks are temporary: collect the output into your organization's approved private storage before the job ends. Supply a new approved interval for each scheduled run; fixed historical example dates do not implement a recurring investigation. This pack does not provision schedules, upload artifacts or store certificates. [Exchange connection modes](https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/connect-exchangeonline?view=exchange-ps).

## Outputs and failure behavior

Each run writes a new GUID-named directory, so existing evidence is not overwritten. `report.json` carries the query bounds, collection state, record count, failure code, limitations and next checks. `messages.csv` is protected against spreadsheet-formula prefixes; `report.html` escapes values. `handoff.md` records the scope and unfinished verification. `events.jsonl` records bounded operational events without access tokens or message bodies. Subjects and IPs are not exported. Sender/recipient addresses and trace IDs remain sensitive organizational data: restrict access and follow your retention policy.

Exit 0 means the requested collection finished (possibly empty), 1 means validation/authentication/collection/output failed, and 2 means capped/partial results. Exit 0 never means the incident was resolved. Retries are bounded and restricted to transient throttling/service errors; permissions are not bypassed. There is no automatic fallback to another tenant or authentication method.

## End-to-end runbook

1. Record impact, topology, sending/receiving direction and a representative sample. Check service health through an approved operator workflow.
2. Run a fixture first to verify local report output. For live use, verify tenant, module and tracing permissions.
3. Collect the narrowest useful trace interval and inspect `collection` before interpreting rows. Correct failed, empty or partial evidence collection first.
4. Match message identifiers, timestamp and NDR generating system. Obtain on-premises or receiving-system evidence where applicable; a 5.7.x code alone is not a root cause.
5. Prepare the handoff or an independently reviewed remediation plan with owner, approval, impact and rollback. This collector makes no changes.
6. After an approved action, run a new bounded sample and record its trace, time and outcome. Keep broader unresolved impact visible.

## Release gate

Before marking tenant-verified: test successful/empty/capped results, wrong tenant, missing permissions, throttling and each advertised authentication mode in a dedicated authorized environment; review report handling and Exchange role assignments. No such live validation is claimed by this version.
