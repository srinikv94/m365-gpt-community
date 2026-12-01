#!/usr/bin/env python3
"""Validate bundled synthetic case contracts or a practice case JSON file."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from investigation.contracts import ContractError, load_json, validate_case, validate_pack

PACK = ROOT / "investigation-packs" / "exchange-external-mail" / "0.1.0.json"
FIXTURES = ROOT / "fixtures" / "investigations" / "exchange"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, help="A synthetic practice case to validate against the bundled pack")
    args = parser.parse_args(argv)
    try:
        pack = validate_pack(load_json(PACK))
        paths = [args.case] if args.case else sorted(FIXTURES.glob("*.case.json"))
        if not paths:
            raise ContractError("/: no case fixtures found")
        for path in paths:
            validate_case(load_json(path), pack)
        print(f"Validated {len(paths)} synthetic practice case contract(s).")
        print("Contract validation only: no diagnosis generated, tenant calls or commands executed.")
        return 0
    except (ContractError, OSError) as error:
        message = str(error) if isinstance(error, ContractError) else "unable to read contract file"
        print(f"Validation failed: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
