---
name: lifetxt-format
description: >-
  Draft, parse, convert, or validate lifetxt Format 1.0 records. Use for life.txt
  grammar, quoting, multiline bodies, repeated details, typed JSON, and parser
  diagnostics, including when working from pasted text without MCP.
---

# Draft and validate lifetxt records

1. Work with the supplied text or explicitly selected file. Keep generated
   records as a draft unless the user has requested a workspace change.
2. Write each item as `[status] type title key:value ...`. Use UTF-8 and
   spaces, with a single space between fields. Blank lines and column-one
   `#` comments may separate records. Put multiline body text on `|` lines
   immediately after its item. Preserve indentation and explicit `parent:`
   links when editing existing records.
3. Double-quote titles and values containing spaces or double quotes. Within
   quotes, escape a literal double quote as `\"` and a literal backslash as
   `\\`. Use `key:value` in the file even when a CLI helper accepts
   `key=value` as an argument.
4. Preserve unknown details and repeated values in order. For typed details,
   `key:json<< VALUE >>` stores a JSON value. A top-level array supplies the
   entire sequence of values for that occurrence, so `tag:json<< ["a","b"] >>`
   represents `tag:a tag:b`. Use a nested array such as
   `options:json<< [["a","b"]] >>` for one array-valued detail. JSON/JSONL
   represents details as arrays. Keep serializer-only fields such as
   `_source_file` out of the record's details.
5. Validate the draft with the installed reference CLI when available.
   Use `--no-files` for syntax and record diagnostics without probing
   attachment paths. With MCP, use `check_line` or `parse_item` for a single
   record and the CLI for inter-record diagnostics. Report errors separately
   from warnings and state if mechanical validation was skipped. Review the
   meaning with the user independently of parse success.

## Example

```text
[ ] T "Draft \"winter\" report" do:2030-01-08 tag:work tag:writing
[N] N "Meeting notes"
| Keep the examples short.
```

```sh
python -m lifetxt check draft.life.txt --no-files
```

For existing data, preserve untouched text, bodies, and detail values rather
than round-tripping a whole file through an interchange format.

[Format 1.0 specification](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/life_txt_format_spec.md) · [Assistant Prompt Profile](https://github.com/Eruhitsuji/lifetxt/blob/main/prompts/lifetxt-assistant.md)
