"""Local-only integration control plane.

Profiles and receipts contain metadata, never input payloads or credentials.
The scoped proposal queue is separate from shared legacy Inbox defaults.
This is an OS-local operator boundary, not a remote authorization provider.
"""

import getpass
import json
import os
import re
import uuid
from pathlib import Path

from .config import config_write_file
from .integration_preview import adapters, preview, read_local_file
from .mutation import hash_text, mutate_text
from .parser import parse_text
from .transaction_policy import permission_report

MAX_PROFILES = 64
MAX_RECEIPTS = 512
MAX_STATE_BYTES = 8 * 1024 * 1024
MAX_QUEUE_BYTES = 32 * 1024 * 1024
HEX = re.compile(r"[0-9a-f]{64}\Z")
PROFILE_ID = re.compile(r"I-[0-9a-f]{32}\Z")
PROPOSAL_ID = re.compile(r"P-[0-9a-f]{8}\Z")


def _canonical(path):
    return os.path.normcase(os.path.realpath(path))


def _scope(config):
    target = config_write_file(config)
    if not target or target == "-":
        raise ValueError("Configure an explicit writable workspace target first.")
    original_target = target
    target = _canonical(target)
    if config.get("workspaces") or config.get("_active_workspace"):
        from .workspace import resolve_workspace

        resolution = resolve_workspace(config, config.get("_active_workspace"))
        if (
            not resolution["ok"]
            or not resolution["write_file"]
            or _canonical(resolution["write_file"]) != target
            or not any(
                source["writable"]
                and target
                in {
                    _canonical(path)
                    for path in [source["resolved_path"], *source["files"]]
                }
                for source in resolution["sources"]
            )
        ):
            raise ValueError("Workspace has no valid resolved writable target.")
    if not os.path.isdir(os.path.dirname(target)):
        raise ValueError("Workspace target directory does not exist.")
    # Invoke the existing CLI write-role guard, not an independent allowlist.
    from .cli import _ensure_writable_path

    _ensure_writable_path(original_target, config, "integration")
    _ensure_writable_path(target, config, "integration")
    owner = str(os.geteuid()) if hasattr(os, "geteuid") else getpass.getuser()
    scope = hash_text(
        json.dumps(
            [
                _canonical(config["_path"]) if config.get("_path") else "",
                config.get("_active_workspace", ""),
                target,
                owner,
            ],
            ensure_ascii=True,
        )
    )
    return scope, target


def _paths(config, create=False):
    scope, target = _scope(config)
    root = Path(target).parent / ".cache" / "lifetxt" / "integration"
    folder = root / scope
    # Refuse symlinked storage components; do not chmod an operator's existing
    # directories. Only the newly created scoped folder is required private.
    for part in (root.parent.parent, root.parent, root, folder):
        if part.is_symlink():
            raise ValueError("Integration storage cannot use symbolic links.")
    if create:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.exists():
        if not folder.is_dir() or permission_report(str(folder))["problems"]:
            raise ValueError("Integration storage is not private to the local user.")
    state = folder / "profiles.json"
    queue = folder / "proposals.json"
    for path in (state, queue):
        if path.is_symlink() or (
            path.exists()
            and (not path.is_file() or permission_report(str(path))["problems"])
        ):
            raise ValueError("Unsafe integration storage file.")
        limit = MAX_STATE_BYTES if path == state else MAX_QUEUE_BYTES
        if path.exists() and path.stat().st_size > limit:
            raise ValueError("Integration storage limit exceeded.")
    return scope, target, state, queue


def _is_hex(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def _is_id(value, pattern):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _decode(text, scope):
    from .inbox import _reject_constant, _unique_object

    if len(text.encode("utf-8")) > MAX_STATE_BYTES:
        raise ValueError("Integration metadata limit exceeded.")
    try:
        data = json.loads(
            text, object_pairs_hook=_unique_object, parse_constant=_reject_constant
        )
        if not isinstance(data, dict) or set(data) != {"version", "scope", "profiles"}:
            raise ValueError
        if (
            type(data["version"]) is not int
            or data["version"] != 1
            or data["scope"] != scope
            or not isinstance(data["profiles"], dict)
        ):
            raise ValueError
        profiles = data["profiles"]
        if len(profiles) > MAX_PROFILES:
            raise ValueError
        allowed = {a.adapter_id for a in adapters() if a.output == "items"}
        for pid, row in profiles.items():
            if (
                not _is_id(pid, PROFILE_ID)
                or not isinstance(row, dict)
                or set(row) != {"adapter", "generation", "enabled", "receipts"}
            ):
                raise ValueError
            if (
                row["adapter"] not in allowed
                or type(row["generation"]) is not int
                or row["generation"] < 1
                or type(row["enabled"]) is not bool
                or not isinstance(row["receipts"], dict)
                or len(row["receipts"]) > MAX_RECEIPTS
            ):
                raise ValueError
            for key, receipt in row["receipts"].items():
                if (
                    not _is_hex(key)
                    or not isinstance(receipt, dict)
                    or set(receipt) != {"generation", "snapshot", "proposal_ids"}
                ):
                    raise ValueError
                generation = receipt["generation"]
                ids = receipt["proposal_ids"]
                if (
                    type(generation) is not int
                    or not 1 <= generation <= row["generation"]
                    or not _is_hex(receipt["snapshot"])
                    or not isinstance(ids, list)
                    or len(ids) > 2000
                    or any(not _is_id(i, PROPOSAL_ID) for i in ids)
                    or key != _receipt_key(generation, receipt["snapshot"])
                    or len(ids) != len(set(ids))
                ):
                    raise ValueError
    except (ValueError, TypeError, KeyError, RecursionError):
        raise ValueError(
            "Invalid integration metadata; repair before retrying."
        ) from None
    return data


def _receipt_key(generation, digest):
    return hash_text(json.dumps([generation, digest]))


def _operate(config, operation, transform):
    scope, target, state, queue = _paths(config, create=True)
    initial = json.dumps({"version": 1, "scope": scope, "profiles": {}})
    result = None

    def replace(text):
        nonlocal result
        data = _decode(text, scope)
        before = json.dumps(data, sort_keys=True)
        result = transform(data["profiles"], scope, target, queue)
        output = json.dumps(data, ensure_ascii=True, indent=2) + "\n"
        _decode(output, scope)
        return text if before == json.dumps(data, sort_keys=True) else output

    mutate_text(
        str(state), replace, operation=operation, create=True, default_text=initial
    )
    return result


def _read_profiles(scope, state):
    try:
        with state.open(encoding="utf-8") as handle:
            return _decode(handle.read(MAX_STATE_BYTES + 1), scope)["profiles"]
    except FileNotFoundError:
        return {}


def list_profiles(config):
    scope, _, state, _ = _paths(config)
    return [
        {
            "id": pid,
            "adapter": row["adapter"],
            "generation": row["generation"],
            "enabled": row["enabled"],
            "receipts": len(row["receipts"]),
        }
        for pid, row in _read_profiles(scope, state).items()
    ]


def create_profile(config, adapter):
    if adapter not in {a.adapter_id for a in adapters() if a.output == "items"}:
        raise ValueError("Adapter cannot stage items; use preview instead.")

    def create(profiles, _scope_id, _target, _queue):
        if len(profiles) >= MAX_PROFILES:
            raise ValueError("Integration profile limit exceeded.")
        pid = "I-" + uuid.uuid4().hex
        profiles[pid] = {
            "adapter": adapter,
            "generation": 1,
            "enabled": False,
            "receipts": {},
        }
        return {"id": pid, "adapter": adapter, "generation": 1, "enabled": False}

    return _operate(config, "integration.create", create)


def _profile(profiles, pid):
    if pid not in profiles:
        raise ValueError("Unknown integration profile in this workspace.")
    return profiles[pid]


def set_enabled(config, pid, enabled):
    def change(profiles, _scope_id, _target, _queue):
        row = _profile(profiles, pid)
        if row["enabled"] != enabled:
            row["enabled"] = enabled
            row["generation"] += 1
        return {"id": pid, "enabled": row["enabled"], "generation": row["generation"]}

    return _operate(config, "integration.enable", change)


def _binding(scope, pid, row):
    if not row["enabled"]:
        raise ValueError("Integration profile is disabled.")
    return {"scope": scope, "profile": pid, "generation": row["generation"]}


def _queue_config(config, target, queue):
    return dict(config, write_file=target, inbox={"proposals_file": str(queue)})


def stage_local(config, pid, generation, path):
    from .inbox import (
        _bound_key,
        _create_change,
        _stage_bound_batch,
        build_create_change,
    )

    # Explicit local file selection, no provider URL or raw payload persistence.
    # Read outside the profile lock; recheck the profile generation under lock.
    scope, _, state_path, _ = _paths(config)
    before = _profile(_read_profiles(scope, state_path), pid)
    if _binding(scope, pid, before)["generation"] != generation:
        raise ValueError("Integration profile generation changed; review it first.")
    raw = read_local_file(path)

    def stage(profiles, scope, target, queue):
        row = _profile(profiles, pid)
        binding = _binding(scope, pid, row)
        if generation != binding["generation"]:
            raise ValueError("Integration profile generation changed; review it first.")
        if row["adapter"] == "ics":
            from .ics import validate_ics_snapshot

            try:
                validate_ics_snapshot(raw.decode("utf-8-sig"), require_events=True)
            except (UnicodeDecodeError, ValueError):
                raise ValueError(
                    "ICS profile requires unique stable event UIDs."
                ) from None
        result = preview(row["adapter"], raw)
        items, diagnostics = parse_text(
            result.candidate_text, check_ids=False, check_references=False
        )
        if len(items) != result.item_count or any(
            d.severity == "error" for d in diagnostics
        ):
            raise ValueError("Candidate normalization failed.")
        digest = hash_text(result.candidate_text)
        key = _receipt_key(generation, digest)
        receipts = row["receipts"]
        if key not in receipts and len(receipts) >= MAX_RECEIPTS:
            raise ValueError("Integration receipt limit exceeded.")
        previous = receipts.get(key)
        # Verify the candidate store even on a known receipt. Failed receipt
        # persistence is recoverable using stable keys; never recreate a missing
        # previously committed queue from a receipt.
        if previous is not None:
            from .inbox import _decode_store

            try:
                _, proposals = _decode_store(queue.read_text(encoding="utf-8"))
            except FileNotFoundError:
                raise ValueError("Integration receipt has no matching queue.") from None
            by_id = {p["id"]: p for p in proposals}
            if len(previous["proposal_ids"]) != len(items) or any(
                i not in by_id
                or by_id[i].get("integration_binding") != binding
                or by_id[i].get("idempotency_key")
                not in {
                    _bound_key(binding, digest, slot, items[slot], row["adapter"]),
                    _bound_key(binding, digest, slot),
                }
                or _create_change(by_id[i])
                != build_create_change(
                    items[slot].kind,
                    items[slot].title,
                    items[slot].details,
                    items[slot].status,
                )
                for slot, i in enumerate(previous["proposal_ids"])
            ):
                raise ValueError("Integration receipt cannot be reconciled.")
            return {
                "profile": pid,
                "generation": generation,
                "proposal_ids": previous["proposal_ids"],
                "replayed": True,
            }
        # Reserve metadata capacity before creating any proposals.
        receipts[key] = {
            "generation": generation,
            "snapshot": digest,
            "proposal_ids": ["P-%08x" % i for i in range(len(items))],
        }
        projected = json.dumps(
            {"version": 1, "scope": scope, "profiles": profiles}, indent=2
        )
        if len(projected.encode("utf-8")) + 1 > MAX_STATE_BYTES:
            raise ValueError("Integration metadata limit exceeded.")
        ids = _stage_bound_batch(
            _queue_config(config, target, queue),
            items,
            binding,
            digest,
            max_bytes=MAX_QUEUE_BYTES,
            adapter_id=row["adapter"],
        )
        receipts[key] = {
            "generation": generation,
            "snapshot": digest,
            "proposal_ids": ids,
        }
        return {
            "profile": pid,
            "generation": generation,
            "proposal_ids": ids,
            "replayed": False,
        }

    return _operate(config, "integration.stage", stage)


def list_proposals(config, pid, show_candidates=False):
    from .inbox import _decode_store, proposal_to_line
    from .write_operations import snapshot

    scope, target, state, queue = _paths(config)
    row = _profile(_read_profiles(scope, state), pid)
    try:
        _, rows = _decode_store(queue.read_text(encoding="utf-8"))
    except FileNotFoundError:
        rows = []
    result = []
    for proposal in rows:
        binding = proposal.get("integration_binding")
        if (
            not isinstance(binding, dict)
            or binding.get("scope") != scope
            or binding.get("profile") != pid
        ):
            continue
        entry = {
            "id": proposal["id"],
            "status": proposal["status"],
            "generation": binding["generation"],
            "recovery_pending": bool(proposal.get("acceptance_intent")),
        }
        if show_candidates:
            entry["candidate"] = proposal_to_line(proposal)
        result.append(entry)
    return {
        "profile": pid,
        "generation": row["generation"],
        "enabled": row["enabled"],
        "target_revision": snapshot(target, allow_missing=True).content_hash,
        "proposals": result,
    }


def accept_local(config, pid, generation, proposal_id, expected_revision=None):
    from .inbox import _accept_local

    def accept(profiles, scope, target, queue):
        row = _profile(profiles, pid)
        binding = _binding(scope, pid, row)
        if binding["generation"] != generation:
            raise ValueError("Integration profile generation changed; review it first.")
        result = _accept_local(
            _queue_config(config, target, queue),
            proposal_id,
            target,
            expected_revision,
            True,
            binding=binding,
        )
        return {
            "id": result["id"],
            "applied": True,
            "recovered": result.get("recovered", False),
        }

    return _operate(config, "integration.accept", accept)


def receipts(config, pid):
    scope, _, state, _ = _paths(config)
    row = _profile(_read_profiles(scope, state), pid)
    return [
        {
            "generation": receipt["generation"],
            "snapshot": receipt["snapshot"],
            "proposal_ids": receipt["proposal_ids"],
            "count": len(receipt["proposal_ids"]),
        }
        for receipt in row["receipts"].values()
    ]


def reject_local(config, pid, generation, proposal_id):
    from .inbox import _find_proposal, _mutate_store, InboxRecoveryError

    def reject(profiles, scope, target, queue):
        row = _profile(profiles, pid)
        binding = _binding(scope, pid, row)
        if binding["generation"] != generation:
            raise ValueError("Integration profile generation changed; review it first.")

        def change(proposals):
            proposal = _find_proposal(proposals, proposal_id)
            if proposal.get("integration_binding") != binding:
                raise ValueError("Integration proposal requires its current profile.")
            if "acceptance_intent" in proposal:
                raise InboxRecoveryError("Resolve interrupted acceptance first.")
            if proposal["status"] == "accepted":
                raise ValueError("Accepted proposals cannot be reopened.")
            proposal["status"] = "rejected"
            return {"id": proposal_id, "status": "rejected"}

        return _mutate_store(
            _queue_config(config, target, queue), "integration.reject", change
        )

    return _operate(config, "integration.reject", reject)
