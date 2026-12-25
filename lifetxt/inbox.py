"""Unified Inbox: reviewable proposals before authoritative writes.

Quick captures, MCP suggestions, and (later) remote/integration events are
staged as ``proposal-v1`` records in an operational store rather than written
straight into life.txt. A person reviews each proposal and accepts, edits,
rejects, defers, or batch-applies it. Only on accept is the change appended to
the workspace write target through the same validated, atomic writer as every
other authoritative mutation.

The store is operational, not authoritative: it holds pending intentions, never
the life.txt truth. Accepting a proposal is the single point where an intention
becomes a record.
"""

from __future__ import unicode_literals

import json
import os
import time
import uuid
from collections import OrderedDict

from .config import config_paths, config_section, config_user_name, config_write_file
from .model import Item
from .mutation import FileLock, MutationConflict, hash_text, mutate_text
from .serializer import item_to_line


PROPOSAL_VERSION = "1"
STATUSES = ("pending", "accepted", "rejected", "deferred")
DEFAULT_STORE = os.path.join(".cache", "lifetxt", "proposals.json")


def proposals_path(config):
    section = config_section(config, "inbox")
    path = section.get("proposals_file") or DEFAULT_STORE
    return os.path.expanduser(str(path))


def load_proposals(config):
    path = proposals_path(config)
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return []
    if isinstance(data, dict):
        data = data.get("proposals", [])
    return [p for p in data if isinstance(p, dict)] if isinstance(data, list) else []


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON member.")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Non-finite JSON number.")


def _validated_proposals(data):
    proposals = data.get("proposals") if isinstance(data, dict) else data
    if not isinstance(proposals, list):
        raise ValueError("Invalid Inbox proposal store; repair before retrying.")
    ids, keys = set(), set()
    for proposal in proposals:
        if not isinstance(proposal, dict):
            raise ValueError("Invalid Inbox proposal record.")
        pid = proposal.get("id")
        key = proposal.get("idempotency_key", "")
        changes = proposal.get("changes")
        if (
            not isinstance(pid, str)
            or not pid
            or not isinstance(key, str)
            or proposal.get("proposal_version") != PROPOSAL_VERSION
            or proposal.get("status") not in STATUSES
            or not isinstance(proposal.get("operation"), str)
            or not isinstance(proposal.get("source"), str)
            or not isinstance(changes, list)
            or any(not isinstance(change, dict) for change in changes)
            or pid in ids
            or (key and key in keys)
        ):
            raise ValueError("Invalid or duplicate Inbox proposal record.")
        ids.add(pid)
        if key:
            keys.add(key)
    return proposals


def _decode_store(text):
    try:
        data = json.loads(
            text, object_pairs_hook=_unique_object, parse_constant=_reject_constant
        )
    except ValueError:
        raise ValueError(
            "Invalid Inbox proposal JSON; repair before retrying."
        ) from None
    return data, _validated_proposals(data)


def _mutate_store(config, operation, transform):
    """Read, check, and update under the same existing file lock.

    Missing stores can be initialized; existing corrupted stores cannot.
    Preserve the legacy wrapper and its metadata, and keep exact bytes on
    no-op retries.
    """
    result = None

    def replace(text):
        nonlocal result
        data, proposals = _decode_store(text)
        before = json.dumps(data, ensure_ascii=False, allow_nan=False)
        result = transform(proposals)
        _validated_proposals(data)
        after = json.dumps(data, ensure_ascii=False, allow_nan=False)
        if before == after:
            return text
        return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"

    mutate_text(
        proposals_path(config),
        replace,
        operation=operation,
        create=True,
        default_text="[]",
    )
    return result


def new_proposal_id():
    return "P-" + uuid.uuid4().hex[:8]


def build_create_change(kind="T", title="", details=None, status="[ ]"):
    return OrderedDict(
        (
            ("op", "create"),
            ("kind", str(kind)),
            ("status", str(status)),
            ("title", str(title)),
            ("details", _normalize_details(details)),
        )
    )


def _normalize_details(details):
    result = OrderedDict()
    for key, value in (details or {}).items():
        if value in (None, ""):
            continue
        if isinstance(value, (list, tuple)):
            values = [str(v) for v in value if str(v) != ""]
        else:
            values = [str(value)]
        if values:
            result[str(key)] = values
    return result


def new_proposal(
    operation,
    source,
    changes,
    warnings=None,
    expected_revision="",
    provenance=None,
    proposal_id=None,
    staged_target=None,
    idempotency_key=None,
):
    return OrderedDict(
        (
            ("proposal_version", PROPOSAL_VERSION),
            ("id", proposal_id or new_proposal_id()),
            ("operation", str(operation)),
            ("source", str(source)),
            ("expected_revision", str(expected_revision or "")),
            ("staged_target", str(staged_target) if staged_target else ""),
            ("idempotency_key", str(idempotency_key) if idempotency_key else ""),
            ("changes", list(changes)),
            ("warnings", list(warnings or [])),
            ("status", "pending"),
            ("provenance", provenance or OrderedDict()),
            ("created", _timestamp()),
        )
    )


def _default_proposal_target(config):
    """Resolve the same default accept target `command_proposal_accept`
    would use, so a stage-time revision snapshot describes the file the
    proposal will most likely be accepted into."""
    target = config_write_file(config)
    if target:
        return target
    paths = config_paths(config)
    return paths[0] if paths else "life.txt"


def _timestamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())


def stage_proposal(config, proposal):
    def transform(proposals):
        key = proposal.get("idempotency_key")
        if key:
            for existing in proposals:
                if existing.get("idempotency_key") == key:
                    if existing.get("operation") == proposal.get(
                        "operation"
                    ) and existing.get("changes") == proposal.get("changes"):
                        return existing
                    raise ValueError(
                        "Idempotency key already used for a different request."
                    )
        proposals.append(proposal)
        return proposal

    return _mutate_store(config, "inbox.stage", transform)


def _idempotent_match(proposals, idempotency_key, change):
    """Find an existing proposal already staged under ``idempotency_key``.

    Returns the matching proposal when its own recorded create-change is
    identical to ``change`` -- a safe-to-retry duplicate, such as an MCP
    client resubmitting `stage_proposal` after a dropped/timed-out response.
    Raises ``ValueError`` when the key was reused for a materially different
    request rather than silently creating a second proposal or silently
    reusing a mismatched one, mirroring the
    ``REMOTE_TRANSACTION_REUSED``/``event_matches`` precedent in
    :mod:`lifetxt.remote_ticket_write_core`. Returns ``None`` when the key is
    not registered yet, so the caller should stage a new proposal.
    """
    for proposal in proposals:
        if not proposal.get("idempotency_key"):
            continue
        if proposal["idempotency_key"] != idempotency_key:
            continue
        if _create_change(proposal) == change:
            return proposal
        raise ValueError(
            "idempotency_key %r was already used to stage a different "
            "request (existing proposal %r)." % (idempotency_key, proposal.get("id"))
        )
    return None


def stage_create(
    config,
    title,
    kind="T",
    details=None,
    source="manual",
    warnings=None,
    status="[ ]",
    idempotency_key=None,
):
    from .write_operations import snapshot

    change = build_create_change(kind=kind, title=title, details=details, status=status)

    def transform(proposals):
        if idempotency_key:
            existing = _idempotent_match(proposals, str(idempotency_key), change)
            if existing is not None:
                return existing
        target = _default_proposal_target(config)
        revision = snapshot(target, allow_missing=True).content_hash
        provenance = OrderedDict((("source", str(source)),))
        proposal = new_proposal(
            "create",
            source,
            [change],
            warnings=warnings,
            expected_revision=revision,
            provenance=provenance,
            staged_target=target,
            idempotency_key=idempotency_key,
        )
        proposals.append(proposal)
        return proposal

    return _mutate_store(config, "inbox.stage", transform)


def _ics_uid_from_change(change):
    if not isinstance(change, dict) or change.get("op") != "create":
        return None
    details = change.get("details")
    if not isinstance(details, dict):
        return None
    source = details.get("source") or []
    uid = details.get("uid") or []
    if (
        isinstance(source, list)
        and source == ["ics"]
        and isinstance(uid, list)
        and len(uid) == 1
        and isinstance(uid[0], str)
    ):
        return uid[0].strip() or None
    return None


def _bound_key(binding, digest, slot, item=None, adapter_id=None):
    if adapter_id == "ics" and item is not None:
        sources = item.details.get("source") or []
        uids = item.details.get("uid") or []
        if sources == ["ics"] and len(uids) == 1 and str(uids[0]).strip():
            identity = [binding, "ics", str(uids[0]).strip()]
        else:
            raise ValueError("ICS integration candidates require one stable UID.")
    else:
        identity = [binding, digest, slot]
    return "integration:" + hash_text(json.dumps(identity, sort_keys=True))


def _stage_bound_batch(config, items, binding, digest, max_bytes, adapter_id=None):
    """Atomically stage a normalized local snapshot in an isolated Inbox."""
    target = _default_proposal_target(config)
    from .write_operations import snapshot

    def transform(proposals):
        revision = snapshot(target, allow_missing=True).content_hash
        by_key = {
            p["idempotency_key"]: p for p in proposals if p.get("idempotency_key")
        }
        result = []
        for slot, item in enumerate(items):
            key = _bound_key(binding, digest, slot, item, adapter_id)
            change = build_create_change(
                item.kind, item.title, item.details, item.status
            )
            existing = by_key.get(key)
            if existing is None and adapter_id == "ics":
                uid = str((item.details.get("uid") or [""])[0]).strip()
                matches = [
                    candidate
                    for candidate in proposals
                    if candidate.get("integration_binding") == binding
                    and _ics_uid_from_change(_create_change(candidate)) == uid
                ]
                if len(matches) > 1:
                    raise ValueError(
                        "Duplicate ICS UID already exists in this profile."
                    )
                if matches:
                    existing = matches[0]
            if existing is not None:
                if (
                    existing.get("integration_binding") != binding
                    or _create_change(existing) != change
                ):
                    raise ValueError(
                        "Integration candidate conflicts with an existing proposal."
                    )
                result.append(existing["id"])
                continue
            proposal = new_proposal(
                "create",
                "integration",
                [change],
                expected_revision=revision,
                staged_target=target,
                idempotency_key=key,
            )
            proposal["integration_binding"] = binding
            proposals.append(proposal)
            result.append(proposal["id"])
        if (
            len(json.dumps(proposals, ensure_ascii=False, indent=2).encode("utf-8")) + 1
            > max_bytes
        ):
            raise ValueError("Integration proposal queue limit exceeded.")
        return result

    return _mutate_store(config, "inbox.integration_stage", transform)


def list_proposals(config, status=None):
    proposals = load_proposals(config)
    if status:
        proposals = [p for p in proposals if p.get("status") == status]
    return proposals


def get_proposal(config, proposal_id):
    for proposal in load_proposals(config):
        if proposal.get("id") == proposal_id:
            return proposal
    return None


def set_status(config, proposal_id, status):
    if status not in STATUSES:
        raise ValueError("Unknown proposal status %r." % status)

    def transform(proposals):
        for proposal in proposals:
            if proposal.get("id") == proposal_id:
                if proposal.get("integration_binding") is not None:
                    raise ValueError(
                        "Integration proposal requires its current profile."
                    )
                if "acceptance_intent" in proposal:
                    raise InboxRecoveryError("Resolve interrupted acceptance first.")
                if proposal["status"] == "accepted" and status != "accepted":
                    raise ValueError("Accepted proposals cannot be reopened.")
                proposal["status"] = status
                return proposal
        raise ValueError("Unknown proposal %r." % proposal_id)

    return _mutate_store(config, "inbox.status", transform)


def edit_proposal(
    config, proposal_id, title=None, details=None, kind=None, status=None
):
    """Edit a pending create proposal's fields before it is applied."""

    def transform(proposals):
        target = None
        for proposal in proposals:
            if proposal.get("id") == proposal_id:
                target = proposal
                break
        if target is None:
            raise ValueError("Unknown proposal %r." % proposal_id)
        if target.get("integration_binding") is not None:
            raise ValueError("Integration proposal requires its current profile.")
        if "acceptance_intent" in target:
            raise InboxRecoveryError("Resolve interrupted acceptance first.")
        if target.get("status") != "pending":
            raise ValueError("Only pending proposals can be edited.")
        change = _create_change(target)
        if change is None:
            raise ValueError("Proposal %r is not a create proposal." % proposal_id)
        if title is not None:
            change["title"] = str(title)
        if kind is not None:
            change["kind"] = str(kind)
        if status is not None:
            change["status"] = str(status)
        if details:
            merged = OrderedDict(change.get("details") or {})
            merged.update(_normalize_details(details))
            change["details"] = merged
        return target

    return _mutate_store(config, "inbox.edit", transform)


def _create_change(proposal):
    for change in proposal.get("changes", []):
        if isinstance(change, dict) and change.get("op") == "create":
            return change
    return None


def proposal_item(proposal):
    """The :class:`~lifetxt.model.Item` a create proposal's change describes,
    without serializing it -- shared by ``proposal_to_line`` and by
    ``apply_proposal``'s ticket-shape detection so both read the identical
    object rather than parsing the change dict twice."""
    change = _create_change(proposal)
    if change is None:
        raise ValueError("Proposal has no create change.")
    return Item(
        status=change.get("status") or "[ ]",
        kind=change.get("kind") or "T",
        title=change.get("title") or "",
        details=change.get("details") or {},
    )


def proposal_to_line(proposal):
    return item_to_line(proposal_item(proposal))


def _ticket_creation_event_line(item, config):
    """A companion ``record:ticket_event`` line for a ticket-shaped create
    proposal, or ``None`` when the proposal is not ticket-shaped or lacks the
    ``id:`` a ticket contract requires (staging does not auto-generate one
    the way ``ticket new`` does, so a proposal missing it cannot get a
    meaningful event either)."""
    from .ticket_project_values import is_ticket

    if not is_ticket(item):
        return None
    ticket_id = (item.details.get("id") or [None])[0]
    if not ticket_id:
        return None
    from .ticket_activity import build_creation_event

    author = (item.details.get("assignee") or [None])[0] or config_user_name(config)
    project = (item.details.get("project") or [None])[0]
    tracker = (item.details.get("tracker") or [None])[0]
    event = build_creation_event(
        ticket_id, author=author, project=project, tracker=tracker
    )
    return item_to_line(event)


class InboxRecoveryError(ValueError):
    """An interrupted acceptance cannot safely be retried automatically."""


def _is_revision(value, allow_missing=False):
    return isinstance(value, str) and (
        (allow_missing and value == "<missing>")
        or (len(value) == 64 and all(c in "0123456789abcdef" for c in value))
    )


def _target_identity(target):
    return hash_text(os.path.normcase(os.path.realpath(target)))


def _find_proposal(proposals, proposal_id):
    for proposal in proposals:
        if proposal["id"] == proposal_id:
            return proposal
    raise ValueError("Unknown proposal %r." % proposal_id)


def _accept_local(
    config, proposal_id, target, expected_revision, use_staged_revision, binding=None
):
    from .write_operations import _parse_or_raise, append_life_records, snapshot

    # Distinct from the store mutation lock: acceptance needs two durable
    # store writes around the existing target CAS. The intent prevents
    # concurrent edit/reject/status transitions between these writes.
    store = os.path.realpath(proposals_path(config))
    target = os.path.realpath(target)
    if store == target:
        raise ValueError("Inbox store cannot be its own write target.")
    with FileLock(store, operation="inbox.accept", lock_path=store + ".accept.lock"):
        current = snapshot(target, allow_missing=True)
        prepared = {}

        def prepare(proposals):
            for other in proposals:
                if other["id"] == proposal_id or "acceptance_intent" not in other:
                    continue
                intent = other["acceptance_intent"]
                if not isinstance(intent, dict) or intent.get(
                    "target"
                ) == _target_identity(target):
                    raise InboxRecoveryError(
                        "Another proposal needs acceptance recovery first."
                    )
            proposal = _find_proposal(proposals, proposal_id)
            if proposal.get("integration_binding") != binding:
                raise ValueError("Integration proposal requires its current profile.")
            if proposal["status"] == "accepted":
                raise ValueError("Proposal %r is already accepted." % proposal_id)
            if binding is not None and proposal["status"] != "pending":
                raise ValueError("Only pending integration proposals may be accepted.")
            line = proposal_to_line(proposal)
            prepared["line"] = line
            intent = proposal.get("acceptance_intent")
            if "acceptance_intent" in proposal:
                if (
                    not isinstance(intent, dict)
                    or set(intent) != {"version", "target", "before", "after"}
                    or intent["version"] != 1
                    or intent["target"] != _target_identity(target)
                    or not _is_revision(intent["before"], allow_missing=True)
                    or not _is_revision(intent["after"])
                    or intent["before"] == intent["after"]
                ):
                    raise InboxRecoveryError("Invalid or different acceptance target.")
                if current.content_hash == intent["after"]:
                    prepared["recovered"] = True
                    prepared["intent"] = intent
                    return
                if current.content_hash != intent["before"]:
                    raise InboxRecoveryError(
                        "Unknown acceptance outcome; review the target manually."
                    )
            else:
                revision = expected_revision
                if (
                    revision is None
                    and use_staged_revision
                    and proposal.get("staged_target")
                    and _target_identity(proposal["staged_target"])
                    == _target_identity(target)
                ):
                    revision = proposal.get("expected_revision") or None
                if revision not in (None, "", current.content_hash):
                    raise ValueError(
                        "Proposal is stale; review the target and re-stage."
                    )
            event_line = _ticket_creation_event_line(proposal_item(proposal), config)
            payload = (
                line + "\n" if event_line is None else line + "\n" + event_line + "\n"
            )
            prefix = (
                ""
                if not current.text or current.text.endswith(("\n", "\r"))
                else current.newline
            )
            replacement = current.text + prefix + payload
            _parse_or_raise(replacement)
            if binding is not None:
                from .parser import parse_text

                _, diagnostics = parse_text(replacement, check_references=False)
                if any(d.severity == "error" for d in diagnostics):
                    raise ValueError("Integration candidate conflicts with the target.")
            intent = {
                "version": 1,
                "target": _target_identity(target),
                "before": current.content_hash,
                "after": hash_text(
                    replacement, encoding=current.encoding, bom=current.bom
                ),
            }
            proposal["acceptance_intent"] = intent
            prepared.update(intent=intent, payload=payload, event_line=event_line)

        _mutate_store(config, "inbox.prepare_accept", prepare)
        result = None
        if not prepared.get("recovered"):
            try:
                result = append_life_records(
                    target,
                    prepared["payload"],
                    expected_revision=prepared["intent"]["before"],
                    operation="inbox.accept",
                )
            except MutationConflict:
                raise InboxRecoveryError(
                    "Acceptance target changed; retry to reconcile or review manually."
                ) from None
        # Finalize only when the planned exact after revision can be observed.
        if (
            snapshot(target, allow_missing=True).content_hash
            != prepared["intent"]["after"]
        ):
            raise InboxRecoveryError(
                "Unknown acceptance outcome; review the target manually."
            )

        def finalize(proposals):
            proposal = _find_proposal(proposals, proposal_id)
            if proposal.get("acceptance_intent") != prepared["intent"]:
                raise InboxRecoveryError("Acceptance intent changed; review manually.")
            proposal["status"] = "accepted"
            del proposal["acceptance_intent"]

        _mutate_store(config, "inbox.finalize_accept", finalize)
        outcome = OrderedDict(
            (
                ("id", proposal_id),
                ("applied", True),
                ("target", target),
                ("line", prepared["line"]),
                ("result", result),
                ("after_revision", prepared["intent"]["after"]),
            )
        )
        if prepared.get("recovered"):
            outcome["recovered"] = True
        if prepared.get("event_line") is not None:
            outcome["event_line"] = prepared["event_line"]
        return outcome


def apply_proposal(
    config, proposal, target, expected_revision=None, use_staged_revision=True
):
    """Apply the current stored proposal, never a stale caller's copy."""
    return accept(
        config, proposal["id"], target, expected_revision, use_staged_revision
    )


def accept(
    config, proposal_id, target, expected_revision=None, use_staged_revision=True
):
    return _accept_local(
        config, proposal_id, target, expected_revision, use_staged_revision
    )


def reject(config, proposal_id):
    return set_status(config, proposal_id, "rejected")


def defer(config, proposal_id):
    return set_status(config, proposal_id, "deferred")


def batch_apply(config, proposal_ids, target, expected_revision=None):
    """Apply several proposals, reporting per-proposal outcomes.

    Only the first proposal in the batch is checked against its own
    stage-time revision (protecting against a change external to this
    batch); once one proposal has been applied, later proposals in the same
    batch skip their own stage-time check, since this batch's own earlier
    writes are expected to have moved the target past what any of them
    individually saw when staged.
    """
    results = []
    use_staged_revision = True
    blocked = False
    for proposal_id in proposal_ids:
        if blocked:
            results.append(
                OrderedDict(
                    (
                        ("id", proposal_id),
                        ("applied", False),
                        ("error", "Earlier acceptance requires recovery."),
                    )
                )
            )
            continue
        try:
            results.append(
                accept(
                    config,
                    proposal_id,
                    target,
                    expected_revision,
                    use_staged_revision=use_staged_revision,
                )
            )
            expected_revision = results[-1]["after_revision"]
            use_staged_revision = False
        except ValueError as exc:
            if isinstance(exc, InboxRecoveryError):
                blocked = True
            results.append(
                OrderedDict(
                    (("id", proposal_id), ("applied", False), ("error", str(exc)))
                )
            )
    applied = sum(1 for r in results if r.get("applied"))
    return OrderedDict(
        (("applied", applied), ("total", len(proposal_ids)), ("results", results))
    )


def inbox_summary(config):
    proposals = load_proposals(config)
    counts = OrderedDict((status, 0) for status in STATUSES)
    for proposal in proposals:
        status = proposal.get("status", "pending")
        counts[status] = counts.get(status, 0) + 1
    return OrderedDict(
        (
            ("total", len(proposals)),
            ("counts", counts),
            ("pending", [p for p in proposals if p.get("status") == "pending"]),
        )
    )
