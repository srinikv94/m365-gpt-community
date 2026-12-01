"""Create/check a deterministic downloadable pack without executing its code."""
from pathlib import Path
import argparse
import io
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/'automation/mail-flow'
OUT=PACK/'mail-flow-pack.zip'
FILES=['Invoke-MailFlowInvestigation.ps1','README.md','fixtures/rejected.json']


def build(check=False):
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            entry=zipfile.ZipInfo(name,date_time=(2026,12,2,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(entry,(PACK/name).read_text(encoding='utf-8').replace('\r\n','\n').encode('utf-8'))
        entry=zipfile.ZipInfo('LICENSE',date_time=(2026,12,2,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
        archive.writestr(entry,(ROOT/'LICENSE').read_bytes().replace(b'\r\n',b'\n'))
    output=buffer.getvalue()
    if check:
        if not OUT.exists() or OUT.read_bytes()!=output:
            print('Automation archive is stale; run python scripts/build_automation_pack.py',file=sys.stderr);return 1
    else:OUT.write_bytes(output)
    print('Executable automation archive validated.');return 0


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true')
    sys.exit(build(parser.parse_args().check))
