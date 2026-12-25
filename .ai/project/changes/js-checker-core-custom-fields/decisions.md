# Decisions

## Reuse the existing generic custom-field contract

Use `lifetxt.custom_fields` and `lifetxt.custom_field_primitives` as the
behavioral reference. The JavaScript implementation remains dependency-free
and shared between the Node CLI and browser checker; Python Core behavior is
not changed by this task.

## Keep ticket custom fields separate

Generic declarations apply to ordinary records only. `record:ticket` keeps its
existing ticket-specific schema and validation path, so generic declarations
do not override ticket privacy or workflow semantics.

## Deliver parity in focused slices

This task covers generic field declarations and value checks. Full `check`
compatibility also includes diagnostic filtering, output formats, exit status,
and I/O behavior; those remain separately tracked under #2210.
