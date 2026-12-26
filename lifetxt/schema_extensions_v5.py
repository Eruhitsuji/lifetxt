"""Schemas for versioned configuration and workspace source manifests."""

from __future__ import unicode_literals

from collections import OrderedDict

from .web_clock_config import CLOCK_FORMAT_PATTERN

BASE = "https://github.com/Eruhitsuji/lifetxt/raw/main/dist/schemas/"
DRAFT = "https://json-schema.org/draft/2020-12/schema"


def _source_manifest_entry():
    return {
        "type": "object",
        "required": ["path"],
        "properties": {
            "path": {"type": "string", "minLength": 1},
            "role": {
                "enum": [
                    "primary",
                    "input",
                    "generated",
                    "archive",
                    "readonly",
                    "reference",
                    "ticket_event",
                    "time_entry",
                ]
            },
            "required": {"type": "boolean"},
            "writable": {"type": "boolean"},
            "default_visible": {"type": "boolean"},
            "format": {"type": "string"},
            "priority": {"type": "integer"},
            "watch": {"type": "boolean"},
            "privacy": {"type": "string"},
            "generated_by": {"type": ["string", "null"]},
            "exclude": {"type": "array", "items": {"type": "string"}},
        },
        "additionalProperties": False,
    }


def _capture_preset():
    non_empty_string = {"type": "string", "minLength": 1}
    return {
        "type": "object",
        "properties": {
            "type": non_empty_string,
            "status": non_empty_string,
            "project": non_empty_string,
            "tags": {"type": "array", "items": non_empty_string},
            "priority": non_empty_string,
        },
        "additionalProperties": False,
    }


def _custom_field_definition():
    non_empty_string = {"type": "string", "minLength": 1}
    return {
        "oneOf": [
            non_empty_string,
            {
                "type": "object",
                "properties": {
                    "type": {
                        "enum": [
                            "string",
                            "integer",
                            "number",
                            "boolean",
                            "date",
                            "datetime",
                            "duration",
                            "enum",
                        ]
                    },
                    "label": non_empty_string,
                    "description": {"type": "string"},
                    "repeatable": {"type": "boolean"},
                    "required": {"type": "boolean"},
                    "enum": {"type": "array", "items": non_empty_string},
                    "values": {"type": "array", "items": non_empty_string},
                    "minimum": {"type": "number"},
                    "maximum": {"type": "number"},
                    "min_length": {"type": "integer", "minimum": 0},
                    "max_length": {"type": "integer", "minimum": 0},
                    "pattern": {"type": "string"},
                    "kinds": {"type": "array", "items": non_empty_string},
                    "projects": {"type": "array", "items": non_empty_string},
                    "filterable": {"type": "boolean"},
                },
                "additionalProperties": False,
            },
        ]
    }


def _report_email_config():
    non_empty_string = {"type": "string", "minLength": 1}
    to_value = {
        "oneOf": [
            non_empty_string,
            {"type": "array", "minItems": 1, "items": non_empty_string},
        ]
    }
    return {
        "type": "object",
        "required": ["to"],
        "properties": {
            "to": to_value,
            "subject": non_empty_string,
            "layout": {"enum": ["default", "structured"]},
            "smtp_host_env": non_empty_string,
            "smtp_port": {"type": "integer", "minimum": 1, "maximum": 65535},
            "smtp_user_env": non_empty_string,
            "smtp_pass_env": non_empty_string,
        },
        "additionalProperties": False,
    }


def _report_section():
    from .report_planning import OPTIONS
    from .report_recent import BOOLEAN_OPTIONS, OPTIONS as RECENT_OPTIONS

    return {
        "type": "object",
        "required": ["type"],
        "properties": {
            "type": {
                "enum": [
                    "review",
                    "stats",
                    "agenda",
                    "command-center",
                    "project-health",
                    "next-actions",
                    "inbox",
                    "ticket-attention",
                    "health",
                    "planning",
                    "recent",
                ]
            },
            "title": {"type": "string", "minLength": 1},
        },
        "additionalProperties": True,
        "if": {"properties": {"type": {"const": "planning"}}},
        "then": {
            "propertyNames": {"enum": ["type", "title", *OPTIONS]},
            "properties": {
                key: {"type": "integer", "minimum": 1, "maximum": maximum}
                for key, (_, maximum) in OPTIONS.items()
            },
        },
        "allOf": [
            {
                "if": {"properties": {"type": {"const": "recent"}}},
                "then": {
                    "propertyNames": {
                        "enum": [
                            "type",
                            "title",
                            *RECENT_OPTIONS,
                            *BOOLEAN_OPTIONS,
                        ]
                    },
                    "properties": {
                        **{
                            key: {"type": "integer", "minimum": 1, "maximum": maximum}
                            for key, (_, maximum) in RECENT_OPTIONS.items()
                        },
                        **{key: {"type": "boolean"} for key in BOOLEAN_OPTIONS},
                    },
                },
            }
        ],
    }


def _report_scope():
    string_or_strings = {
        "oneOf": [
            {"type": "string", "minLength": 1},
            {
                "type": "array",
                "minItems": 1,
                "items": {"type": "string", "minLength": 1},
            },
        ]
    }
    return {
        "type": "object",
        "properties": {
            "project": string_or_strings,
            "tag": string_or_strings,
            "type": string_or_strings,
            "status": string_or_strings,
            "person": string_or_strings,
            "open": {"type": "boolean"},
        },
        "additionalProperties": False,
    }


def _report_profile():
    non_empty_string = {"type": "string", "minLength": 1}
    return {
        "type": "object",
        "required": ["period"],
        "properties": {
            "period": {"enum": ["daily", "weekly", "monthly"]},
            "output": non_empty_string,
            "title": non_empty_string,
            "project": non_empty_string,
            "type": non_empty_string,
            "tag": non_empty_string,
            "open": {"type": "boolean"},
            "mode": {"enum": ["replace", "create", "append"]},
            "frontmatter": {"type": "boolean"},
            "sections": {
                "type": "array",
                "minItems": 1,
                "items": _report_section(),
            },
            "format": {"enum": ["markdown", "json", "html"]},
            "audience": {"enum": ["private", "external"]},
            "compare": {"enum": ["previous"]},
            "scope": _report_scope(),
            "email": _report_email_config(),
        },
        "additionalProperties": False,
    }


def schema_bundle_v5():
    from .schema_extensions_v34 import resource_remote_schema

    source = {
        "oneOf": [
            {"type": "string", "minLength": 1},
            _source_manifest_entry(),
        ]
    }
    workspace = {
        "type": "object",
        "properties": {
            "sources": {"type": "array", "items": source},
            "paths": {"type": "array", "items": source},
            "write_file": {"type": "string"},
        },
        "additionalProperties": True,
    }
    return OrderedDict(
        (
            (
                "workspace-source-manifest-v1.schema.json",
                {
                    "$schema": DRAFT,
                    "$id": BASE + "workspace-source-manifest-v1.schema.json",
                    "title": "lifetxt workspace source manifest v1",
                    "type": "object",
                    "required": ["manifest_version", "name", "sources"],
                    "properties": {
                        "manifest_version": {"const": 1},
                        "name": {"type": "string"},
                        "legacy": {"type": "boolean"},
                        "base_dir": {"type": "string"},
                        "write_file": {"type": ["string", "null"]},
                        "input_paths": {"type": "array", "items": {"type": "string"}},
                        "default_visible_paths": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                        "generated_paths": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                        "archive_paths": {"type": "array", "items": {"type": "string"}},
                        "ok": {"type": "boolean"},
                        "sources": {"type": "array", "items": {"type": "object"}},
                        "diagnostics": {"type": "array", "items": {"type": "object"}},
                    },
                    "additionalProperties": True,
                },
            ),
            (
                "config-v1.schema.json",
                {
                    "$schema": DRAFT,
                    "$id": BASE + "config-v1.schema.json",
                    "title": "lifetxt configuration v1",
                    "type": "object",
                    "properties": {
                        "remote": resource_remote_schema(),
                        "config_version": {"type": "integer", "minimum": 1},
                        "default_workspace": {"type": "string"},
                        "web": {
                            "type": "object",
                            "additionalProperties": True,
                            "properties": {
                                "allowed_hosts": {
                                    "type": "array",
                                    "items": {"type": "string", "minLength": 1},
                                },
                                "display": {
                                    "type": "object",
                                    "additionalProperties": True,
                                    "properties": {
                                        "title": {
                                            "type": "string",
                                            "maxLength": 80,
                                            "default": "",
                                        },
                                        "elements": {
                                            "type": "array",
                                            "uniqueItems": True,
                                            "default": [
                                                "title",
                                                "clock",
                                                "date",
                                                "next_event",
                                                "statuses",
                                                "tasks",
                                                "updated",
                                            ],
                                            "items": {
                                                "type": "string",
                                                "enum": [
                                                    "title",
                                                    "clock",
                                                    "date",
                                                    "next_event",
                                                    "statuses",
                                                    "tasks",
                                                    "updated",
                                                ],
                                            },
                                        },
                                        "refresh_seconds": {
                                            "type": "integer",
                                            "minimum": 30,
                                            "maximum": 86400,
                                            "default": 300,
                                        },
                                        "task_limit": {
                                            "type": "integer",
                                            "minimum": 1,
                                            "maximum": 8,
                                            "default": 5,
                                        },
                                        "horizon_days": {
                                            "type": "integer",
                                            "minimum": 1,
                                            "maximum": 14,
                                            "default": 7,
                                        },
                                        "scroll_mode": {
                                            "type": "string",
                                            "enum": ["auto", "fit"],
                                            "default": "auto",
                                        },
                                    },
                                },
                                "top_clock": {
                                    "type": "object",
                                    "additionalProperties": True,
                                    "properties": {
                                        "enabled": {"type": "boolean", "default": True},
                                        "format": {
                                            "type": "string",
                                            "minLength": 1,
                                            "maxLength": 128,
                                            "pattern": CLOCK_FORMAT_PATTERN,
                                            "default": "HH:mm",
                                        },
                                        "show_date": {
                                            "type": "boolean",
                                            "default": False,
                                        },
                                        "date_separator": {
                                            "type": "string",
                                            "enum": ["-", "/"],
                                            "default": "-",
                                        },
                                        "timezone": {
                                            "type": "string",
                                            "minLength": 1,
                                            "maxLength": 128,
                                            "default": "main",
                                            "description": "main, browser-local, or a validated IANA timezone name",
                                        },
                                        "show_timezone": {
                                            "type": "boolean",
                                            "default": False,
                                        },
                                    },
                                },
                            },
                        },
                        "paths": {"type": "array", "items": {"type": "string"}},
                        "write_file": {"type": "string"},
                        "config": {
                            "type": "object",
                            "properties": {
                                "write": {
                                    "type": "object",
                                    "properties": {
                                        "require_revision": {"type": "boolean"},
                                    },
                                    "additionalProperties": True,
                                },
                            },
                            "additionalProperties": True,
                        },
                        "workspaces": {
                            "type": "object",
                            "additionalProperties": workspace,
                        },
                        "workspace": {
                            "type": "object",
                            "properties": {
                                "max_total_source_bytes": {
                                    "type": "integer",
                                    "minimum": 1,
                                },
                            },
                            "additionalProperties": True,
                        },
                        "update": {
                            "type": "object",
                            "properties": {
                                "repository": {"type": "string"},
                            },
                            "additionalProperties": True,
                        },
                        "backup": {
                            "type": "object",
                            "properties": {
                                "enabled": {"type": "boolean"},
                                "destination": {"type": "string"},
                                "sources": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "source_identity": {"type": "string"},
                                "keep_last": {"type": "integer", "minimum": 1},
                                "remote": {
                                    "type": "object",
                                    "properties": {
                                        "backend": {
                                            "type": "string",
                                            "enum": ["rclone"],
                                        },
                                        "target": {"type": "string"},
                                        "rclone_bin": {
                                            "oneOf": [
                                                {"type": "string"},
                                                {
                                                    "type": "array",
                                                    "items": {"type": "string"},
                                                },
                                            ]
                                        },
                                    },
                                    "additionalProperties": True,
                                },
                            },
                            "additionalProperties": True,
                        },
                        "profiles": {
                            "type": "object",
                            "additionalProperties": {"type": "object"},
                        },
                        "reports": {
                            "type": "object",
                            "additionalProperties": _report_profile(),
                        },
                        "tui": {
                            "type": "object",
                            "properties": {
                                "bindings": {
                                    "type": "object",
                                    "additionalProperties": {
                                        "oneOf": [
                                            {"type": "string", "minLength": 1},
                                            {
                                                "type": "array",
                                                "minItems": 1,
                                                "items": {
                                                    "type": "string",
                                                    "minLength": 1,
                                                },
                                            },
                                        ]
                                    },
                                },
                            },
                            "additionalProperties": True,
                        },
                        "capture": {
                            "type": "object",
                            "properties": {
                                "presets": {
                                    "type": "object",
                                    "additionalProperties": _capture_preset(),
                                },
                            },
                            "additionalProperties": True,
                        },
                        "custom_fields": {
                            "type": "object",
                            "additionalProperties": _custom_field_definition(),
                        },
                        "defaults": {
                            "type": "object",
                            "properties": {
                                "person": {"type": "string"},
                                "timezone": {"type": "string"},
                            },
                            "additionalProperties": True,
                        },
                    },
                    "additionalProperties": True,
                },
            ),
        )
    )


def schema_samples_v5():
    return OrderedDict(
        (
            (
                "workspace-source-manifest-v1.schema.json",
                {
                    "manifest_version": 1,
                    "name": "default",
                    "legacy": False,
                    "base_dir": "/srv/lifetxt",
                    "write_file": "/srv/lifetxt/life.txt",
                    "input_paths": ["/srv/lifetxt/life.txt"],
                    "default_visible_paths": ["/srv/lifetxt/life.txt"],
                    "generated_paths": [],
                    "archive_paths": [],
                    "ok": True,
                    "sources": [{"path": "life.txt", "role": "primary"}],
                    "diagnostics": [],
                },
            ),
            (
                "config-v1.schema.json",
                {
                    "config_version": 1,
                    "default_workspace": "personal",
                    "config": {"write": {"require_revision": False}},
                    "workspaces": {
                        "personal": {
                            "sources": [
                                "life.txt",
                                {
                                    "path": ".generated/cal.life.txt",
                                    "role": "generated",
                                },
                            ],
                            "write_file": "life.txt",
                        }
                    },
                    "workspace": {"max_total_source_bytes": 67108864},
                    "update": {"repository": "Eruhitsuji/lifetxt"},
                    "reports": {
                        "weekly": {
                            "period": "weekly",
                            "output": "reports/{iso_year}-W{iso_week}.md",
                            "mode": "replace",
                            "frontmatter": True,
                            "sections": [{"type": "planning", "horizon_days": 7}],
                            "email": {
                                "to": "reports@example.com",
                                "layout": "structured",
                            },
                        }
                    },
                    "defaults": {"person": "self", "timezone": "Asia/Tokyo"},
                    "custom_fields": {
                        "energy": {
                            "type": "enum",
                            "values": ["low", "medium", "high"],
                            "kinds": ["J", "N"],
                            "filterable": True,
                        }
                    },
                },
            ),
        )
    )


def install_schema_extensions_v5():
    from . import release_policy, safety_foundation

    if getattr(release_policy, "_lifetxt_schema_extensions_v5", False):
        return
    original_bundle = safety_foundation.schema_bundle
    original_samples = release_policy._schema_samples

    def schema_bundle():
        result = OrderedDict(original_bundle())
        result.update(schema_bundle_v5())
        return result

    def schema_samples():
        result = OrderedDict(original_samples())
        result.update(schema_samples_v5())
        return result

    safety_foundation.schema_bundle = schema_bundle
    release_policy.schema_bundle = schema_bundle
    release_policy._schema_samples = schema_samples
    release_policy._lifetxt_schema_extensions_v5 = True
