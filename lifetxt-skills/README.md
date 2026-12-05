# lifetxt Agent Skills

Six [Agent Skills](https://agentskills.io/specification) for working with
Format 1.0 and the lifetxt CLI or MCP tools. Each folder can be used on its own.
The same instructions can guide an agent working only with text supplied by
the user.

| Skill | Use it to |
| --- | --- |
| [lifetxt-format](lifetxt-format/SKILL.md) | Draft, convert or validate records, including multiline and typed details |
| [lifetxt-semantics](lifetxt-semantics/SKILL.md) | Interpret types, states, times and explicit relations |
| [lifetxt-query](lifetxt-query/SKILL.md) | Find records, build an agenda or retrieve current Personal Context |
| [lifetxt-mutation](lifetxt-mutation/SKILL.md) | Preview and apply scoped changes with conflict handling |
| [lifetxt-review](lifetxt-review/SKILL.md) | Summarize activity or reconstruct what was known at a historical cutoff |
| [lifetxt-privacy](lifetxt-privacy/SKILL.md) | Limit source access and prepare a minimal copy for sharing |

## Use the skills

1. Download a folder from the table or copy it from a repository checkout.
   Keep its original name and its `SKILL.md` together. For a client that
   supports Agent Skills, put the folder in a location the client scans for
   skills or import it using the client's documented procedure.
2. Ask for a skill by name. For a chat or agent without a skills loader,
   paste or attach the relevant `SKILL.md` and the smallest excerpt needed.
   Include any task-specific documentation excerpt if the agent cannot access
   the linked reference.
3. If the agent can run local commands, it can use the CLI examples with the
   authorized files. If MCP is available, discover its tools and schemas from
   the active connection. Skills themselves confer no file or tool access.

```text
Use lifetxt-semantics and lifetxt-format to draft a task I plan to do on
2030-01-08 and must finish by 2030-01-10. Return a draft record.
```

```text
Use lifetxt-query and lifetxt-review to summarize the completed work in the
supplied excerpt for 2030-01-07 through 2030-01-13 in Asia/Tokyo.
Report only project-level counts.
```

The [Format 1.0 specification](../docs/en/life_txt_format_spec.md) and the
installed version's `--help` and advertised MCP schemas are authoritative.
The individual skills link to public references on `main` so they can be
copied on their own. For a released version, prefer the documentation from
the corresponding repository tag and check command availability locally.

[AI integration guide](../docs/en/ai-integration.md) · [日本語ガイド](../docs/ja/ai-integration.md#agent-skills)
