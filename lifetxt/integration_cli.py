"""CLI for explicitly selected local integration previews."""

from dataclasses import asdict
import json
import sys

from .atomic import write_console_text
from .integration_preview import adapters, preview, read_local_file
from . import integration_state as state


def register_integration_parser(subparsers):
    parser = subparsers.add_parser(
        "integration",
        help="Discover, preview and explicitly stage local external data.",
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
    profiles = commands.add_parser("profiles", help="List local connection profiles.")
    profiles.set_defaults(func=command_profiles)
    create = commands.add_parser(
        "profile-create", help="Create a disabled local profile."
    )
    create.add_argument(
        "--adapter",
        required=True,
        choices=[a.adapter_id for a in adapters() if a.output == "items"],
    )
    create.set_defaults(func=command_create)
    for action in ("enable", "disable"):
        toggle = commands.add_parser(action, help=f"{action.capitalize()} a profile.")
        toggle.add_argument("profile")
        toggle.set_defaults(func=command_toggle, enabled=(action == "enable"))
    stage = commands.add_parser(
        "stage", help="Stage an explicit local file for review."
    )
    stage.add_argument("profile")
    stage.add_argument("path")
    stage.add_argument("--generation", required=True, type=int)
    stage.set_defaults(func=command_stage)
    proposals = commands.add_parser("proposals", help="List scoped Inbox candidates.")
    proposals.add_argument("profile")
    proposals.add_argument("--show-candidates", action="store_true")
    proposals.set_defaults(func=command_proposals)
    accept = commands.add_parser(
        "accept", help="Explicitly accept a scoped Inbox candidate."
    )
    accept.add_argument("profile")
    accept.add_argument("proposal")
    accept.add_argument("--generation", required=True, type=int)
    accept.add_argument(
        "--expected-revision",
        help="Explicit override after reviewing current target revision.",
    )
    accept.set_defaults(func=command_accept)
    receipt = commands.add_parser("receipts", help="List local import receipts.")
    receipt.add_argument("profile")
    receipt.set_defaults(func=command_receipts)
    reject = commands.add_parser("reject", help="Reject a scoped Inbox candidate.")
    reject.add_argument("profile")
    reject.add_argument("proposal")
    reject.add_argument("--generation", required=True, type=int)
    reject.set_defaults(func=command_reject)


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


def _config(args):
    return getattr(args, "config_data", None) or {}


def command_profiles(args):
    return _print_json(state.list_profiles(_config(args)))


def command_create(args):
    return _print_json(state.create_profile(_config(args), args.adapter))


def command_toggle(args):
    return _print_json(state.set_enabled(_config(args), args.profile, args.enabled))


def command_stage(args):
    return _print_json(
        state.stage_local(_config(args), args.profile, args.generation, args.path)
    )


def command_proposals(args):
    return _print_json(
        state.list_proposals(_config(args), args.profile, args.show_candidates)
    )


def command_accept(args):
    return _print_json(
        state.accept_local(
            _config(args),
            args.profile,
            args.generation,
            args.proposal,
            args.expected_revision,
        )
    )


def command_receipts(args):
    return _print_json(state.receipts(_config(args), args.profile))


def command_reject(args):
    return _print_json(
        state.reject_local(_config(args), args.profile, args.generation, args.proposal)
    )
