"""Offline executable-pack checks. No tenant credentials or network calls."""
import csv
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'automation/mail-flow/Invoke-MailFlowInvestigation.ps1'
FIXTURE=ROOT/'automation/mail-flow/fixtures/rejected.json'
PWSH=shutil.which('pwsh')


@unittest.skipUnless(PWSH, 'PowerShell is required for executable-pack validation')
class MailFlowPackTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def run_pack(self, data=None, extra=(), env=None):
        fixture=FIXTURE
        if data is not None:
            fixture=self.root/'fixture.json'
            fixture.write_text(json.dumps(data),encoding='utf-8')
        entry=SCRIPT
        if env and env.get('M365_TEST_MODULE'):
            # PowerShell can rebuild PSModulePath at startup. Set it inside the
            # isolated child and preload the explicit mock, never a user module.
            entry=self.root/'mock-entry.ps1'
            quote=lambda s:"'"+str(s).replace("'","''")+"'"
            entry.write_text('$env:PSModulePath='+quote(self.root/'modules')+'+[IO.Path]::PathSeparator+(Join-Path $PSHOME "Modules")\nImport-Module '+quote(env['M365_TEST_MODULE'])+' -Global -Force\n& '+quote(SCRIPT)+' @args\nexit $LASTEXITCODE\n',encoding='utf-8')
        result=subprocess.run([PWSH,'-NoProfile','-File',str(entry),'-FixturePath',str(fixture),
                               '-OutputDirectory',str(self.root/'reports'),*extra],
                              capture_output=True,text=True,timeout=30,env=env)
        reports=list((self.root/'reports').glob('mail-flow-*/report.json'))
        report=json.loads(reports[-1].read_text(encoding='utf-8-sig')) if reports else None
        return result,report,reports[-1].parent if reports else None

    def test_full_fixture_run_creates_all_reports_without_message_content(self):
        result,report,directory=self.run_pack()
        self.assertEqual(0,result.returncode,result.stdout+result.stderr)
        self.assertEqual('Complete',report['collection'])
        self.assertEqual(2,report['resultCount'])
        self.assertEqual('Fixture',report['mode'])
        for name in ('report.json','messages.csv','report.html','handoff.md','events.jsonl'):
            self.assertTrue((directory/name).is_file(),name)
        self.assertNotIn('Subject',report['records'][0])
        self.assertIn('does not establish tenant-wide resolution',(directory/'handoff.md').read_text())

    def test_empty_query_is_not_failure_or_a_delivery_conclusion(self):
        data=json.loads(FIXTURE.read_text());data['records']=[]
        result,report,directory=self.run_pack(data)
        self.assertEqual(0,result.returncode)
        self.assertEqual('Empty',report['collection'])
        self.assertEqual([],report['records'])
        self.assertEqual(1,len((directory/'messages.csv').read_text().splitlines()))

    def test_failed_diagnostic_has_nonzero_exit_and_no_fake_rows(self):
        data=json.loads(FIXTURE.read_text());data['simulateFailure']=True
        result,report,_=self.run_pack(data)
        self.assertEqual(1,result.returncode)
        self.assertEqual('Failed',report['collection'])
        self.assertEqual('permission_denied',report['failureCode'])
        self.assertEqual([],report['records'])

    def test_cap_is_partial_and_machine_detectable(self):
        result,report,_=self.run_pack(extra=('-ResultLimit','1'))
        self.assertEqual(2,result.returncode)
        self.assertEqual('Partial',report['collection'])
        self.assertEqual(1,report['resultCount'])

    def test_filters_are_applied_in_fixture_mode(self):
        result,report,_=self.run_pack(extra=('-RecipientAddress','support@partner.example'))
        self.assertEqual(0,result.returncode)
        self.assertEqual(1,report['resultCount'])
        self.assertEqual('Failed',report['records'][0]['Status'])

    def test_reports_escape_html_and_csv_formulas(self):
        data=json.loads(FIXTURE.read_text());data['records'][0]['Status']='=1+1<script>alert(1)</script>'
        _,_,directory=self.run_pack(data)
        html=(directory/'report.html').read_text()
        self.assertNotIn('<script>',html)
        self.assertIn('&lt;script&gt;',html)
        with (directory/'messages.csv').open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        self.assertTrue(rows[0]['Status'].startswith("'="))

    def test_invalid_interval_fails_before_authentication_or_collection(self):
        data=json.loads(FIXTURE.read_text());data['endUtc']='2026-11-01T00:00:00Z'
        result,report,_=self.run_pack(data)
        self.assertEqual(1,result.returncode)
        self.assertIsNone(report)

    def test_repeated_runs_do_not_overwrite_evidence(self):
        self.run_pack();self.run_pack()
        self.assertEqual(2,len(list((self.root/'reports').glob('mail-flow-*/report.json'))))

    def mock_environment(self, wrong_tenant=False):
        module=self.root/'modules/ExchangeOnlineManagement/3.7.0';module.mkdir(parents=True)
        (module/'ExchangeOnlineManagement.psd1').write_text("@{RootModule='mock.psm1';ModuleVersion='3.7.0';GUID='49978ca9-576a-458f-8470-7099ed115a74';FunctionsToExport='*'}")
        (module/'mock.psm1').write_text('''
function Get-ConnectionInformation { [CmdletBinding()]param() [pscustomobject]@{State='Connected';TenantID=$env:TEST_TENANT} }
function Get-MessageTraceV2 { [CmdletBinding()]param($StartDate,$EndDate,$ResultSize,$RecipientAddress,$SenderAddress)
  if($env:TEST_DENIED -eq 'true'){throw '403 permission denied'}
  $script:attemptCount++
  if($env:TEST_RETRY -eq 'true' -and $script:attemptCount -eq 1){throw '429 throttled'}
  [pscustomobject]@{Received=[datetime]::UtcNow.AddMinutes(-30);Status='Delivered';MessageTraceId='mock-only';SenderAddress='sender@example.com';RecipientAddress=$RecipientAddress}
}
function Connect-ExchangeOnline { [CmdletBinding()]param($ShowBanner,$CommandName,[switch]$ManagedIdentity,$Organization,$AppId,$CertificateThumbprint) }
function Disconnect-ExchangeOnline { [CmdletBinding(SupportsShouldProcess)]param() }
$script:attemptCount=0
''',encoding='utf-8')
        env=os.environ.copy();env['PSModulePath']=str(self.root/'modules')+os.pathsep+env.get('PSModulePath','')
        env['M365_TEST_MODULE']=str(module/'ExchangeOnlineManagement.psd1')
        env['TEST_TENANT']='00000000-0000-0000-0000-000000000002' if wrong_tenant else '00000000-0000-0000-0000-000000000001'
        return env

    def live_arguments(self):
        now=datetime.now(timezone.utc)
        stamp=lambda t:t.strftime('%Y-%m-%dT%H:%M:%SZ')
        return ('-Mode','Live','-ExpectedTenantId','00000000-0000-0000-0000-000000000001',
                '-RecipientAddress','support@partner.example','-StartUtc',stamp(now-timedelta(hours=1)),'-EndUtc',stamp(now))

    def test_mocked_live_adapter_uses_tenant_and_query_contract(self):
        result,report,_=self.run_pack(extra=self.live_arguments(),env=self.mock_environment())
        self.assertEqual(0,result.returncode,result.stdout+result.stderr)
        self.assertEqual('Live',report['mode'])
        self.assertEqual('Complete',report['collection'])
        self.assertEqual(1,report['resultCount'])

    def test_wrong_tenant_blocks_the_mocked_query(self):
        result,report,_=self.run_pack(extra=self.live_arguments(),env=self.mock_environment(True))
        self.assertEqual(1,result.returncode)
        self.assertEqual('tenant_mismatch',report['failureCode'])
        self.assertEqual([],report['records'])

    def test_mocked_permission_failure_is_not_retried_as_success(self):
        env=self.mock_environment();env['TEST_DENIED']='true'
        result,report,_=self.run_pack(extra=self.live_arguments(),env=env)
        self.assertEqual(1,result.returncode)
        self.assertEqual('permission_denied',report['failureCode'])
        self.assertEqual(1,report['attempts'])

    def test_mocked_unattended_authentication_paths(self):
        env=self.mock_environment()
        for mode in ('ManagedIdentity','Certificate'):
            extra=(*self.live_arguments(),'-Authentication',mode,'-Organization','tenant.onmicrosoft.com')
            if mode=='Certificate':extra+=('-AppId','00000000-0000-0000-0000-000000000003','-CertificateThumbprint','A'*40)
            with self.subTest(mode=mode):
                result,report,_=self.run_pack(extra=extra,env=env)
                self.assertEqual(0,result.returncode,result.stdout+result.stderr)
                self.assertEqual('Complete',report['collection'])

    def test_mocked_transient_failure_retries_with_a_bound(self):
        env=self.mock_environment();env['TEST_RETRY']='true'
        result,report,_=self.run_pack(extra=(*self.live_arguments(),'-MaxAttempts','2'),env=env)
        self.assertEqual(0,result.returncode,result.stdout+result.stderr)
        self.assertEqual(2,report['attempts'])


if __name__=='__main__':unittest.main()
