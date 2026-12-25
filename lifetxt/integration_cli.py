"""CLI for explicitly selected local integration previews."""

from dataclasses import asdict
import json
import sys

from .atomic import write_console_text
from .integration_preview import adapters, preview, read_local_file


def register_integration_parser(subparsers):
    parser = subparsers.add_parser(
        "integration", help="Discover and preview local external data adapters."
    )
    commands = parser.add_subparsers(dest="integration_command", required=True)
    listing = commands.add_parser("list", help="List supported local preview adapters.")
    listing.set_defaults(func=command_list)
    inspect = commands.add_parser(
        "preview", help="Preview a local file without writes."
    )
    inspect.add_argument("path", help="Explicitly selected local file.")
    inspect.add_argument(
        "--adapter", required=True, choices=[a.adapter_id for a in adapters()]
    )
    inspect.add_argument(
        "--show-candidates",
        action="store_true",
        help="Include candidate record text (may contain private information).",
    )
    inspect.set_defaults(func=command_preview)


def _print_json(value):
    # ASCII-escaped JSON also prevents control characters from reaching a terminal.
    write_console_text(
        sys.stdout, json.dumps(value, ensure_ascii=True, indent=2) + "\n"
    )
    return 0


def command_list(_args):
    return _print_json(
        {
            "schema": "lifetxt-integration-adapters-v1",
            "adapters": [asdict(a) for a in adapters()],
        }
    )


def command_preview(args):
    result = preview(args.adapter, read_local_file(args.path))
    return _print_json(result.as_dict(show_candidates=args.show_candidates))
