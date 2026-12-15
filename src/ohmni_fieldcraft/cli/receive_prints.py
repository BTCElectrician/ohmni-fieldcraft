"""Preview and confirm one handoff. No account, uploads or background sync."""

import json
from pathlib import Path

from ohmni_fieldcraft.starter.organize import OrganizeError
from ohmni_fieldcraft.starter.receive import ORIGINS, receive, reopen


def register(commands):
    cli = commands.add_parser(
        "receive-prints", help="Preview selected PDF copies for one job inbox.", allow_abbrev=False
    )
    target = cli.add_mutually_exclusive_group(required=True)
    target.add_argument("--inbox", type=Path, help="Existing approved job inbox.")
    target.add_argument("--check", type=Path, help="Recheck a previously saved Prints folder.")
    cli.add_argument("--from", dest="origin", choices=ORIGINS)
    cli.add_argument(
        "--file",
        type=Path,
        action="append",
        help="One selected local PDF. Repeat for each.",
    )
    cli.add_argument(
        "--approve", help="Preview fingerprint, only after the user approves the exact copy."
    )


def run(args):
    try:
        if args.check is not None:
            if args.origin or args.file or args.approve is not None:
                raise OrganizeError("Recheck the saved folder by itself.")
            result = reopen(args.check)
        elif args.origin and args.file:
            result = receive(args.inbox, args.origin, args.file, args.approve)
        else:
            raise OrganizeError("Select a source and the PDF files to preview.")
    except OrganizeError as exc:
        result = {"status": "hold", "reason": str(exc), "copies_checked": exc.completed}
    except (OSError, ValueError, RuntimeError):
        result = {
            "status": "hold",
            "reason": "Check access, filenames, saved copies and the inbox outside Fieldcraft.",
        }
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 3 if result["status"] == "hold" else 0
