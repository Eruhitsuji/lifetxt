---
name: lifetxt-mutation
description: >-
  Propose or apply an authorized lifetxt create, edit, completion, cancellation,
  or deletion. Use when a request would change life.txt, a lifetxt workspace,
  an MCP proposal inbox, or a Remote record.
---

# Change lifetxt records safely

1. Identify the requested operation, intended workspace, authoritative write
   target and affected record. Resolve existing records by exact ID and scope.
   For an ID-less record, require an unambiguous file and record span grounded
   in a fresh read. Clarify ambiguity before editing and keep the result as a
   proposal unless the user authorizes a write.
2. Read the current record and source state. Prepare the smallest change and
   preserve IDs, references, custom and repeated details, body text and
   unaffected content. Check for duplicate creates. For deletion, inspect
   dependent and child records within the authorized sources, show the
   consequences and get explicit approval for the exact deletion. A request
   to cancel usually calls for `[-]` rather than removing the record.
3. Validate on a draft or temporary copy. Show the proposed change and confirm
   any bulk or destructive write, or follow the selected interface's
   confirmation workflow. Distinguish a normal completion from generating a
   new recurring instance. For a Personal Context correction, preserve the
   previous record and use the documented correction workflow when appropriate.
4. Apply through the authorized interface.

   - **Text or CLI:** Use the operation's supported preview flag where
     available. If doing a direct text edit, apply a narrow patch only if the
     source still matches the reviewed version. If there is a concurrent
     writer and no guarded write path, leave the patch as a proposal.
   - **MCP:** Use `stage_proposal` under the `assist` profile when appropriate.
     With an authorized write tool, preview with `dry_run: true` when offered
     by the schema. Use `get_file_state` and supply its target
     `file_hash` as `expected_file_hash` where supported. The server assigns
     IDs for `create_item`. A full record passed to `capture_item` may retain
     an explicit ID, subject to duplicate checks.
   - **Remote:** Use the documented authoritative write route and its
     revision guard. Preserve the transaction ID only for an exact retry
     after an uncertain response where the route supports idempotent replay.

5. On conflict, refresh, recompute the change and review any differences
   before applying. A revision from a new read alone does not validate an old
   proposal. After a write, re-read the affected record or inspect the
   returned result and verify the resulting state. Report what was proposed,
   staged, applied or skipped. After a timeout, check whether the change
   already exists before repeating it.

## Example

Preview a completion that can create the next recurring instance.

```sh
python -m lifetxt complete life.txt task_123 --date 2030-01-08 --dry-run
```

[CLI reference](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/cli.md) · [MCP write safety](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/ai-integration.md#4-write-safety) · [Remote CLI writes](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/remote-client-writes.md) · [Personal Context corrections](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/personal-context-toolkit.md)
