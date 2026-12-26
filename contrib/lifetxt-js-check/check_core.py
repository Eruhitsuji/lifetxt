"""Compare shared behavior and explicit compatibility gaps with Python Core."""

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from lifetxt.attachments import hash_directory
from lifetxt.model import DATETIME_KEYS, DATE_KEYS, DATE_OR_DATETIME_KEYS, TIME_OR_DATETIME_KEYS
from lifetxt.model import KNOWN_KEYS, REFERENCE_KEYS, STATUS_STATE_VALUES
from lifetxt.parser import parse_text
from lifetxt.custom_fields import generic_custom_field_diagnostics


DIAGNOSTIC_MAP = json.loads(
    Path(__file__).with_name("diagnostic-map.json").read_text(encoding="utf-8")
)
JS_CODES = {entry["code"]: symbolic for symbolic, entry in DIAGNOSTIC_MAP.items()}
CORE_CODES = {js: core for core, js in JS_CODES.items()}


@dataclass(frozen=True)
class Case:
    name: str
    text: str
    core: tuple[tuple[str, str, int, int | None], ...] = ()
    # None derives the JS expectations from the mapped Core codes.
    js: tuple[tuple[str, str, int], ...] | None = None
    same_items: bool = True
    diagnostic_keys: tuple[str, ...] = ()
    diagnostic_parts: tuple[str, ...] = ()
    duplicate_ids: tuple[tuple[str, int], ...] = ()
    reference_targets: tuple[str, ...] = ()
    cycle_paths: tuple[tuple[str, ...], ...] = ()
    child_counts: tuple[int, ...] = ()
    check_cli: bool = False

    def expected_js(self):
        if self.js is not None:
            return self.js
        return tuple(
            (severity, JS_CODES[code], line)
            for severity, code, line, _ in self.core
        )


def cases():
    return [
        Case(
            "official website sample",
            Path("website/example.txt").read_text(encoding="utf-8"),
        ),
        Case(
            "Unicode, CRLF, quotes, repeated details and body",
            '#! format_version: 1\r\n'
            '[ ] T "日本語😀 \\"引用\\"" tag:one tag:"two words" custom:ok\r\n'
            '[N] J Journal on:2026-11-07\r\n'
            '| Text\r\n'
            '| 続き\r\n',
            core=(("warning", "W106", 2, None),),
            diagnostic_keys=("custom",),
        ),
        Case(
            "Note review policy is a type-specific field",
            "[N] N Fact id:fact person:self review:never\n"
            "[ ] T Task id:task review:never\n",
            core=(("warning", "W106", 2, None),),
            diagnostic_keys=("review",),
        ),
        Case(
            "malformed detail after a Unicode title",
            "# comment\n[ ] T 日本😀 tag=value\n[ ] T next\n",
            core=(("error", "E010", 2, 11),),
            same_items=False,
        ),
        Case(
            "unclosed title",
            '# comment\r\n[ ] T "bad\r\n[ ] T next\r\n',
            core=(("error", "E018", 2, 7),),
            same_items=False,
        ),
        Case(
            "orphan body",
            "# comment\n| orphan\n[ ] T next\n",
            core=(("error", "E019", 2, 1),),
        ),
        Case(
            "unknown quoted escape",
            '# comment\n[ ] T "\\q"\n',
            core=(("warning", "W005", 2, 8),),
        ),
        Case(
            "chained backslash joins with CRLF and a subsequent body line",
            '# comment\r\n[ ] T "long\\  \r\n  title" \\ \r\n'
            ' tag:one\r\n| body\r\n[ ] T next\r\n',
        ),
        Case(
            "dangling backslash before a final newline",
            "[ ] T title \\\n tag:one\\ \n",
            core=(("error", "E020", 2, 8),),
        ),
        Case(
            "backslash joins into a body line",
            "[ ] T title\\\n  |body\n[ ] T next\n",
            core=(("error", "E021", 2, 1),),
        ),
        Case(
            "multiline JSON object, tabs, quoted marker and following detail",
            '[ ] T title options:json<<\r\n\t{"note":"a >> b","nested":[1,true,null]}\r\n'
            '>> tag:after\r\n[ ] T next',
            core=(("warning", "W106", 1, None),),
            diagnostic_keys=("options",),
        ),
        Case(
            "JSON top-level array, empty array and nested array",
            '[ ] T title tag:a tag:json<< ["b","c"] >> tag:d '
            'options:json<< [] >> map:json<< [["a"]] >>',
            core=(("warning", "W106", 1, None), ("warning", "W106", 1, None)),
            diagnostic_keys=("options", "map"),
        ),
        Case(
            "malformed JSON recovers at a following detail",
            '[ ] T title tag:json<<\n  ["inside >> string",]\n>> tag:after\n[ ] T next',
            core=(("error", "E023", 1, 17),),
        ),
        Case(
            "unclosed JSON recovers at the next item",
            '[ ] T title tag:json<<\n  ["inside >> string"]\n[ ] T next',
            core=(("error", "E023", 1, 17),),
        ),
        Case(
            "duplicate JSON key after escape decoding",
            '[ ] T title tag:json<< {"k":1,"\\u006b":2} >>',
            core=(("error", "E023", 1, 17),),
        ),
        Case(
            "non-finite JSON number",
            "[ ] T title tag:json<< 1e999 >>",
            core=(("error", "E023", 1, 17),),
        ),
        Case(
            "JSON marker literals",
            "[ ] T title tag:json<< tag:after\n[ ] T next tag:json<<",
        ),
        Case(
            "JSON with backslash line joins and a body line",
            '[ ] T title \\\n tag:json<<\n ["one"]\n >> \\\n tag:two\n| body',
        ),
        Case(
            "empty JSON body value list may be followed by a body line",
            "[ ] T title body:json<< [] >>\n| body",
        ),
        Case(
            "non-text JSON body cannot be followed by a body line",
            "[ ] T title body:json<< null >>\n| body",
            core=(("error", "E022", 2, 1),),
        ),
        Case(
            "nearest parent across comments, body lines, siblings and roots",
            "[ ] T Root id:root\n  [ ] T Child id:child\n    | child body\n"
            "# separator\n\n    [ ] T Grandchild\n  [ ] T Sibling\n"
            "[ ] T New id:new\n  [ ] T Child\n",
        ),
        Case(
            "explicit parent takes precedence and empty JSON parent can be inferred",
            "[N] N Other id:other\n[ ] T Parent id:parent\n"
            "  [ ] T Overrides parent:other\n"
            "  [ ] T Empty parent:json<< [] >> tag:keep\n",
        ),
        Case(
            "unavailable parent warnings and no fallback to a more distant ancestor",
            "  [ ] T Orphan\n[ ] T Root id:root\n"
            "  [ ] T WithoutId\n    [ ] T Grandchild\n  [ ] T Sibling\n",
            core=(("warning", "W220", 1, 3), ("warning", "W221", 4, 5)),
        ),
        Case(
            "valid leap dates and clock offsets in all supported shapes",
            "[ ] T title on:2000-02-29 from:0001-01-01T00:00Z "
            "to:9999-12-31T23:59:59.999999+2359 "
            "due:2024-02-29 at:23:59:59.1-00:30 at:2024-02-29T12:00\n",
        ),
        Case(
            "invalid calendar day, date-only and date-or-time distinctions",
            "[ ] T title due:2026-02-30 on:2024-02-29T12:00 "
            "from:2024-02-29 at:2024-02-29",
            core=(
                ("warning", "W203", 1, None), ("warning", "W201", 1, None),
                ("warning", "W202", 1, None), ("warning", "W204", 1, None),
            ),
            diagnostic_keys=("due", "on", "from", "at"),
        ),
        Case(
            "date values must be text with one error per field",
            '[ ] T title due:json<< ["invalid", null, 1] >> on:json<< "2024-02-29" >>',
            core=(("error", "E025", 1, None),),
            diagnostic_keys=("due",),
        ),
        Case(
            "repeat values are each checked, while malformed item syntax suppresses format warnings",
            "[ ] T title due:2024-02-29 due:1900-02-29 due:2024-04-31\n"
            "[ ] T malformed due:invalid body:a body:b\n| ambiguous",
            core=(("warning", "W203", 1, None), ("warning", "W203", 1, None),
                  ("error", "E022", 3, 1)),
            diagnostic_keys=("due", "due"),
        ),
        Case(
            "event end is earlier by one microsecond",
            "[ ] E title from:2026-12-01T09:00:00.000002 to:2026-12-01T09:00:00.000001",
            core=(("warning", "W206", 1, None),),
            diagnostic_keys=("to",),
        ),
        Case(
            "event compares the first endpoint values and accepts equal datetimes",
            "[ ] E title from:0001-01-01T00:00:00.0 "
            "to:0001-01-01T00:00 to:0001-01-01T00:00:00.000001",
        ),
        Case(
            "invalid event endpoint is reported without a range warning",
            "[ ] E title from:2026-12-01T09:00 to:2026-12-01T24:00",
            core=(("warning", "W202", 1, None),),
            diagnostic_keys=("to",),
        ),
        Case(
            "wrong temporal value type suppresses the range warning",
            "[ ] E title from:2026-12-01T09:00 to:json<< [\"2026-12-01T08:00\",null] >>",
            core=(("error", "E025", 1, None),),
            diagnostic_keys=("to",),
        ),
        Case(
            "valid simple repeats and explicit recurrence bounds",
            "[ ] T title repeat:daily repeat:weekly repeat:monthly repeat:yearly "
            "repeat:weekdays interval:+2 count:1_000 until:2026-12-31",
        ),
        Case(
            "valid RRULEs, last value for repeated parts and mixed-case part names",
            "[ ] E title repeat:RRULE:freq=yearly;BYMONTH=1,12;BYDAY=-1fr;BYMONTHDAY=-1,31;"
            "WKST=su;INTERVAL=2;COUNT=4;UNTIL=20281231T235959Z "
            "repeat:RRULE:FREQ=HOURLY;FREQ=WEEKLY;BYDAY=MO,TU;UNTIL=20281231T235959+0900",
        ),
        Case(
            "invalid simple recurrence, interval and count",
            "[ ] T title repeat:Daily repeat:rrule:FREQ=DAILY interval:0 count:2.5",
            core=(("warning", "W205", 1, None), ("warning", "W205", 1, None),
                  ("warning", "W219", 1, None), ("warning", "W219", 1, None)),
            diagnostic_keys=("repeat", "repeat", "interval", "count"),
        ),
        Case(
            "non-text recurrence fields report one error per key",
            '[ ] T title repeat:json<< ["invalid",null] >> interval:json<< 2 >> '
            'count:json<< true >>',
            core=(("error", "E025", 1, None),) * 3,
            diagnostic_keys=("repeat", "interval", "count"),
        ),
        Case(
            "RRULE primary warnings retain Core's order and suppress fallback checks",
            "[ ] E title repeat:RRULE:FREQ=HOURLY;X=1;Z=2;COUNT=0;INTERVAL=-1;"
            "UNTIL=20260230;BYDAY=2MO;BYMONTH=13;JUNK",
            core=(("warning", "W223", 1, None),) * 6,
            diagnostic_keys=("repeat",) * 6,
            diagnostic_parts=("FREQ", "KEY", "INTERVAL", "COUNT", "UNTIL", "BYDAY"),
        ),
        Case(
            "short and nested JSON requirements with known reference targets",
            '[ ] T Review id:review\n[ ] T Materials id:materials\n'
            '[ ] T Submit requires:review=in_progress,done requires:"materials=[ ]" '
            'requires:json<< {"all":[{"id":"review","state":["done","[?]"]},'
            '{"any":["materials=not_started","review=[x]"]}]} >>\n',
        ),
        Case(
            "invalid requires value reports one error per value in order",
            '[ ] T Submit requires:bad() requires:=done requires:review=done, '
            'requires:json<< [true,{"id":42,"state":"done"},{"id":"a\\u0085b","state":"done"},'
            '{"id":"a","state":[]},{"id":"a","state":"done","extra":true},{"any":[]}] >>\n',
            core=(("error", "E024", 1, None),) * 9,
            diagnostic_keys=("requires",) * 9,
            diagnostic_parts=("shape", "id", "state", "shape", "id", "id", "state", "shape", "shape"),
        ),
        Case(
            "requires group reports only its first invalid child",
            '[ ] T Submit requires:json<< {"any":["=done","review=unknown"]} >>',
            core=(("error", "E024", 1, None),),
            diagnostic_keys=("requires",),
            diagnostic_parts=("id",),
        ),
        Case(
            "allows 32 nested requires groups",
            '[ ] T Review id:review\n[ ] T Submit requires:json<< '
            + '{"all":[' * 32 + '"review=done"' + ']}' * 32 + ' >>',
        ),
        Case(
            "rejects 33 nested requires groups",
            '[ ] T Submit requires:json<< '
            + '{"any":[' * 33 + '"review=done"' + ']}' * 33 + ' >>',
            core=(("error", "E024", 1, None),),
            diagnostic_keys=("requires",),
            diagnostic_parts=("depth",),
        ),
        Case(
            "compact ID syntax and Core trailing LF behavior",
            '[ ] T title id:Cal.1@host/path:code_2-test id:9 '
            'id:json<< "legacy\\n" >>',
        ),
        Case(
            "invalid ID characters, position and empty values",
            '[ ] T title id:_leading id:"has space" id:日本語 id:"" id:""',
            core=(("warning", "W214", 1, None),) * 5,
            diagnostic_keys=("id",) * 5,
        ),
        Case(
            "duplicate IDs in original order and subsequent items",
            "[ ] T one id:Example id:example id:Example id:other\n"
            "[ ] T two id:other id:Example\n",
            core=(("warning", "W213", 1, None), ("warning", "W213", 2, None),
                  ("warning", "W213", 2, None)),
            diagnostic_keys=("id",) * 3,
            duplicate_ids=(("Example", 1), ("other", 1), ("Example", 1)),
        ),
        Case(
            "only one non-text ID error per field",
            '[ ] T title id:json<< [1,null,"has space"] >>',
            core=(("error", "E025", 1, None),),
            diagnostic_keys=("id",),
        ),
        Case(
            "noncanonical keys warn in field order and custom JSON stays typed",
            '[ ] T Item My-Key:json<< {"enabled":true} >> owner:json<< ["one",null,1] >> '
            'custom_key:json<< [false] >>',
            core=(("warning", "W105", 1, None), ("warning", "W106", 1, None),
                  ("error", "E025", 1, None), ("warning", "W106", 1, None)),
            diagnostic_keys=("My-Key", "My-Key", "owner", "custom_key"),
        ),
        Case(
            "record-owned fields only lose the custom warning on matching records",
            "[ ] T Item record:TiCkEt component:backend vendor_field:yes\n"
            "[ ] T Ordinary component:backend",
            core=(("warning", "W106", 1, None), ("warning", "W106", 2, None)),
            diagnostic_keys=("vendor_field", "component"),
            check_cli=True,
        ),
        # These expectations document gaps for the staged Core-compatible checker.
        Case(
            "JSON integer outside JavaScript's safe integer range",
            "[ ] T title options:json<< 9007199254740993 >>",
            core=(("warning", "W106", 1, None),),
            js=(("unsupported", "json-integer-precision", 1), ("warning", "custom-detail-key", 1)),
            diagnostic_keys=("options",),
            same_items=False,
        ),
        Case(
            "non-ASCII digits accepted by Core outside the documented date format",
            "[ ] T title on:２０２４-02-29",
            js=(("warning", "invalid-date", 1),),
            diagnostic_keys=("on",),
        ),
        Case(
            "Core also indexes truthy non-text IDs after reporting a type error",
            "[ ] T One id:json<< true >>\n[ ] T Two id:True",
            core=(("error", "E025", 1, None), ("warning", "W213", 2, None)),
            js=(("error", "detail-expects-text", 1),),
            diagnostic_keys=("id",),
        ),
        Case(
            "regular and requires references are reported in separate passes",
            "[ ] T Lookup id:lookup requires:missing=done ref:unknown\n"
            "[ ] T Target id:dup id:dup\n"
            '[ ] T Source id:source ref:dup related:source '
            'requires:json<< {"any":["dup=done","dup=maybe","source=done"]} >>\n',
            core=(("warning", "W213", 2, None), ("warning", "W215", 1, None),
                  ("warning", "W218", 3, None), ("warning", "W216", 3, None),
                  ("warning", "W215", 1, None), ("warning", "W218", 3, None),
                  ("warning", "W216", 3, None)),
            diagnostic_keys=("id", "ref", "ref", "related", "requires", "requires", "requires"),
            duplicate_ids=(("dup", 2),),
            reference_targets=("unknown", "dup", "source", "missing", "dup", "source"),
        ),
        Case(
            "all standard reference keys use Core's order and exact ID matching",
            "[ ] T Target id:Known\n[ ] T Source "
            + " ".join(f"{key}:known" for key in reversed(REFERENCE_KEYS)),
            core=(("warning", "W106", 2, None),) * 4
                 + (("warning", "W215", 2, None),) * len(REFERENCE_KEYS),
            diagnostic_keys=tuple(reversed(REFERENCE_KEYS[-4:])) + REFERENCE_KEYS,
            reference_targets=("known",) * len(REFERENCE_KEYS),
        ),
        Case(
            "invalid reference token still participates in string lookup",
            '[ ] T Source parent:"has space"\n[ ] T Target id:"has space"',
            core=(("warning", "W214", 1, None), ("warning", "W214", 2, None)),
            js=(("warning", "invalid-reference-id", 1), ("warning", "invalid-id", 2)),
            diagnostic_keys=("parent", "id"),
        ),
        Case(
            "cycles in all supported graphs, including inverse blocks",
            "[ ] T A id:a parent:b depends_on:b blocks:b duplicate_of:b "
            "replaced_by:b follows:b realizes:b\n"
            "[ ] T B id:b parent:a duplicate_of:a replaced_by:a follows:a realizes:a",
            core=(("warning", "W106", 1, None),) * 4
                 + (("warning", "W106", 2, None),) * 4
                 + tuple(("warning", code, 1, None)
                         for code in ("W217", "W227", "W228", "W229", "W230", "W231")),
            js=(("warning", "custom-detail-key", 1),) * 4
               + (("warning", "custom-detail-key", 2),) * 4
               + (("warning", "reference-cycle", 1),) * 6,
            diagnostic_keys=REFERENCE_KEYS[-4:] * 2 + ("parent", "depends_on") + REFERENCE_KEYS[-4:],
            cycle_paths=(("a", "b", "a"),) * 6,
        ),
        Case(
            "ambiguous IDs do not form a cycle",
            "[ ] T A id:a parent:b\n[ ] T B id:b parent:a\n[ ] T Copy id:b",
            core=(("warning", "W213", 3, None), ("warning", "W218", 1, None)),
            diagnostic_keys=("id", "parent"),
            duplicate_ids=(("b", 2),),
            reference_targets=("b",),
        ),
        Case(
            "inferred parent closes a cycle before requires diagnostics",
            "[ ] T A id:a parent:b requires:missing=done\n  [ ] T B id:b",
            core=(("warning", "W217", 1, None), ("warning", "W215", 1, None)),
            diagnostic_keys=("parent", "requires"),
            reference_targets=("missing",),
            cycle_paths=(("a", "b", "a"),),
        ),
        Case(
            "temporal reference warnings run in Core order and use authored dates",
            "[ ] T Old id:old on:2026-10-10\n"
            "[ ] T Replacement id:replacement on:2026-10-07\n"
            "[ ] T Source id:source due:2026-10-08T23:30-11:00 "
            "do:2026-10-15 follows:old replaced_by:replacement",
            core=(("warning", "W106", 3, None), ("warning", "W106", 3, None),
                  ("warning", "W244", 3, None), ("warning", "W244", 3, None)),
            js=(("warning", "custom-detail-key", 3),) * 2
               + (("warning", "temporal-reference-order", 3),) * 2,
            diagnostic_keys=("follows", "replaced_by", "replaced_by", "follows"),
            reference_targets=("replacement", "old"),
        ),
        Case(
            "invalid first value falls back to the next temporal field",
            "[ ] T Old id:old from:2026-10-09T00:00Z\n"
            "[ ] T New id:new due:invalid due:2026-10-12 do:2026-10-08 follows:old",
            core=(("warning", "W203", 2, None), ("warning", "W106", 2, None),
                  ("warning", "W244", 2, None)),
            js=(("warning", "invalid-date-or-datetime", 2), ("warning", "custom-detail-key", 2),
                ("warning", "temporal-reference-order", 2)),
            diagnostic_keys=("due", "follows", "follows"),
            reference_targets=("old",),
        ),
        Case(
            "same authored dates remain comparable as equal across offsets",
            "[ ] T Old id:old due:2026-10-09T00:00+14:00\n"
            "[ ] T New id:new due:2026-10-09T23:59-10:00 replaced_by:old",
            core=(("warning", "W106", 2, None),),
            diagnostic_keys=("replaced_by",),
        ),
        Case(
            "completed item has open prerequisites and explicit and inferred children",
            "[x] T Parent id:p done:2026-10-01 depends_on:child requires:missing=done\n"
            "  [/] T Child id:child\n"
            "[?] T Other parent:p\n[x] T ClosedChild parent:p done:2026-10-01",
            core=(("warning", "W224", 1, None), ("warning", "W215", 1, None),
                  ("warning", "W225", 1, None)),
            diagnostic_keys=("depends_on", "requires", "id"),
            reference_targets=("child", "missing", "p"),
            child_counts=(2,),
            check_cli=True,
        ),
        Case(
            "ambiguous prerequisite and last matching parent",
            "[ ] T Old id:p\n[-] T Last id:p\n"
            "[x] T Done done:2026-10-01 depends_on:p\n[>] T Child parent:p",
            core=(("warning", "W213", 2, None), ("warning", "W218", 3, None),
                  ("warning", "W218", 4, None), ("warning", "W225", 2, None)),
            diagnostic_keys=("id", "depends_on", "parent", "id"),
            duplicate_ids=(("p", 1),),
            reference_targets=("p", "p", "p"),
            child_counts=(1,),
            check_cli=True,
        ),
        Case(
            "resolved closed prerequisite and closed children are accepted",
            "[x] T Parent id:p done:2026-10-01 depends_on:child\n"
            "  [-] T Child id:child\n  [N] N Note",
            check_cli=True,
        ),
        Case(
            "status items accept every known state and open or closed markers",
            "\n".join(f"[/] S Working from:2026-10-01T09:00+0900 state:{value}"
                      for value in STATUS_STATE_VALUES)
            + "\n[x] S Done from:2026-10-01T09:00 to:2026-10-01T10:00 state:custom",
        ),
        Case(
            "status item missing required details and marker",
            "[ ] S Missing",
            core=(("error", "E201", 1, None), ("error", "E203", 1, None),
                  ("warning", "W209", 1, None)),
            diagnostic_keys=("from", "state", "to"),
        ),
        Case(
            "status datetime warnings precede strict errors",
            "[/] S Working from:2026-10-01 from:no to:invalid state:unknown",
            core=tuple((severity, code, 1, None) for severity, code in (
                ("warning", "W202"), ("warning", "W202"), ("warning", "W202"),
                ("warning", "W207"), ("error", "E202"), ("error", "E202"),
                ("error", "E204"), ("warning", "W208"),
            )),
            diagnostic_keys=("from", "from", "to", "state", "from", "from", "to", "to"),
        ),
        Case(
            "status type error suppresses its item-level checks",
            "[ ] S Wrong state:json<< 3 >>",
            core=(("error", "E025", 1, None),),
            diagnostic_keys=("state",),
        ),
        Case(
            "status checks use key presence for empty JSON value lists",
            "[x] S Empty from:json<< [] >> to:json<< [] >> state:json<< [] >>",
        ),
        Case(
            "message missing participants and a notification boundary",
            "[N] M Missing notify_to:2026-10-01",
            core=(("warning", "W101", 1, None), ("error", "E205", 1, None),
                  ("error", "E206", 1, None), ("warning", "W210", 1, None),
                  ("warning", "W212", 1, None)),
            diagnostic_keys=("sender", "recipient", "notify_from"),
        ),
        Case(
            "date-only notification end equals 23:59:59",
            "[/] M Message sender:self recipient:a recipient:b "
            "notify_from:2026-10-01T23:59:59 notify_to:2026-10-01",
        ),
        Case(
            "date-only notification end and its next microsecond",
            "[ ] M Message sender:self recipient:a "
            "notify_from:2026-10-01T23:59:59.000001 notify_to:2026-10-01",
            core=(("warning", "W211", 1, None),),
            diagnostic_keys=("notify_to",),
        ),
        Case(
            "message participant types suppress interval diagnostics",
            "[ ] M Message sender:json<< true >> notify_from:2026-10-01",
            core=(("error", "E025", 1, None),),
            diagnostic_keys=("sender",),
        ),
        Case(
            "invalid notification datetime only gets a value warning",
            "[ ] M Message sender:self recipient:a notify_from:invalid notify_to:2026-10-01",
            core=(("warning", "W203", 1, None),),
            diagnostic_keys=("notify_from",),
        ),
        Case(
            "progress percent and fractions with out-of-range and typed inputs",
            '[ ] T Work progress:33.3% progress:3/5 progress:101% progress:4/3\n'
            '[ ] T Typed progress:json<< 25 >>',
            core=(("warning", "W230", 1, None), ("warning", "W230", 1, None),
                  ("error", "E025", 2, None)),
            diagnostic_keys=("progress",) * 3,
        ),
        Case(
            "progress history gaps, continuity, time order and current mismatch",
            "[ ] T Work id:work progress:25%\n"
            "[N] N First record:progress_event id:PE-work-000001 parent:work "
            "at:2026-11-27T10:00:00Z sequence:1 transaction:tx1 operation:set "
            f"source_revision:{'a' * 64} before_missing:true after_progress:10%\n"
            "[N] N Last record:progress_event id:PE-work-000003 parent:work "
            "at:2026-11-27T09:00:00Z sequence:3 transaction:tx3 operation:set "
            f"source_revision:{'b' * 64} before_progress:0% after_progress:50%",
            core=tuple(("warning", code, 3, None) for code in ("W240", "W241", "W242", "W243")),
            diagnostic_keys=("sequence", "before_progress", "at", "progress"),
            check_cli=True,
        ),
        Case(
            "progress event malformed evidence fields",
            "[N] N Event record:progress_event at:bad sequence:0 "
            "source_revision:bad operation:bad after_progress:105%",
            core=tuple(("warning", code, 1, None) for code in (
                "W204", "W231", "W233", "W234", "W235", "W236", "W237", "W238",
            )),
            diagnostic_keys=("at", "record", "at", "sequence", "source_revision",
                             "operation", "before_progress", "after_progress"),
            diagnostic_parts=("id, parent, transaction",),
            check_cli=True,
        ),
        Case(
            "item event partial history can begin after sequence one",
            "[ ] T Item id:p\n"
            '[N] N Event record:item_event id:IE-p-000007 parent:p event:status_changed '
            'at:2026-11-27T09:00:00Z sequence:7 transaction:tx7 '
            f"source_revision:{'a' * 64} "
            'before_status:"[/]" after_status:"[ ]"',
            check_cli=True,
        ),
        Case(
            "item history sequence and status continuity",
            "[ ] T Item id:p\n"
            '[N] N First record:item_event id:IE-p-000002 parent:p event:created '
            'at:2026-11-27T10:00:00Z sequence:2 transaction:tx2 '
            f"source_revision:{'a' * 64} "
            'item_kind:T item_title:Item after_status:"[ ]"\n'
            '[N] N Last record:item_event id:IE-p-000004 parent:p event:completed '
            'at:2026-11-27T09:00:00Z sequence:4 transaction:tx4 '
            f"source_revision:{'b' * 64} "
            'before_status:"[/]" after_status:"[x]"',
            core=tuple(("warning", code, line, None) for code, line in (
                ("W273", 3), ("W275", 2), ("W274", 3), ("W276", 3), ("W277", 3),
            )),
            diagnostic_keys=("sequence", "sequence", "at", "before_status", "after_status"),
            check_cli=True,
        ),
        Case(
            "item event schedule shape and malformed envelope",
            "[N] N Event record:item_event event:schedule_changed field:wrong rogue:x at:08:00 sequence:0",
            core=tuple(("warning", code, 1, None) for code in (
                "W106", "W261", "W261", "W264", "W265", "W266", "W268", "W269", "W269",
            )),
            js=tuple(("warning", code, 1) for code in (
                "custom-detail-key", "item-event-missing", "item-event-cardinality", "item-event-unknown-field",
                "item-event-timestamp", "item-event-sequence", "item-event-field",
                "item-event-schedule-value", "item-event-schedule-value",
            )),
            diagnostic_keys=("rogue", "record", "record", "record", "at", "sequence", "field", "before", "after"),
            diagnostic_parts=("id, parent, transaction, source_revision",
                              "id, parent, transaction, source_revision", "rogue"),
            check_cli=True,
        ),
        Case(
            "note and journal markers and completion field presence",
            "[N] T Task\n[ ] N Note\n[x] J Journal\n"
            "[/] T Task done:invalid\n"
            "[x] S Status from:2026-11-27T09:00 to:2026-11-27T10:00 state:focus\n"
            "[x] T Empty done:json<< [] >>",
            core=tuple(("warning", code, line, None) for code, line in (
                ("W101", 1), ("W102", 2), ("W102", 3), ("W103", 3),
                ("W104", 4), ("W203", 4),
            )),
            diagnostic_keys=("done", "done", "done"),
        ),
        Case(
            "duration suggestions and importance cardinality",
            '[ ] T Work est:90 elapsed:" 1H5M " est:1h75m elapsed:bad importance:high importance:low\n'
            '[ ] T Typed est:json<< 30 >> importance:json<< [] >>',
            core=tuple((severity, code, line, None) for severity, code, line in (
                ("warning", "W222", 1), ("warning", "W222", 1), ("warning", "W222", 1),
                ("warning", "W226", 1), ("warning", "W231", 1),
                ("error", "E025", 2), ("warning", "W231", 2),
            )),
            js=tuple((severity, code, line) for severity, code, line in (
                ("warning", "noncompact-duration", 1), ("warning", "noncompact-duration", 1),
                ("warning", "noncompact-duration", 1), ("warning", "invalid-duration", 1),
                ("warning", "invalid-importance", 1), ("error", "detail-expects-text", 2),
                ("warning", "invalid-importance", 2),
            )),
            diagnostic_keys=("est", "est", "elapsed", "elapsed", "importance", "est", "importance"),
            diagnostic_parts=("1h30m", "2h15m", "1h05m"),
        ),
        Case(
            "non-text reference produces a type error and is not resolved in JS",
            '[ ] T Source ref:json<< [null,"missing"] >>',
            core=(("error", "E025", 1, None), ("warning", "W215", 1, None),
                  ("warning", "W215", 1, None)),
            js=(("error", "detail-expects-text", 1), ("warning", "missing-reference", 1)),
            diagnostic_keys=("ref", "ref"),
            reference_targets=("missing",),
        ),
    ] + [
        Case(
            f"invalid RRULE: {rule}",
            f"[ ] E title repeat:RRULE:{rule}",
            core=(("warning", "W223", 1, None),),
            diagnostic_keys=("repeat",),
            diagnostic_parts=(part,),
        )
        for rule, part in (
            ("COUNT=2", "FREQ"),
            ("FREQ=MONTHLY;BYDAY=2XX", "BYDAY"),
            ("FREQ=MONTHLY;BYDAY=MO,", "BYDAY"),
            ("FREQ=MONTHLY;BYDAY=0MO", "BYDAY"),
            ("FREQ=MONTHLY;BYDAY=xxMO", "BYDAY"),
            ("FREQ=WEEKLY;BYDAY=MO;BYMONTHDAY=1", "BYMONTHDAY"),
            ("FREQ=MONTHLY;BYMONTHDAY=-32", "BYMONTHDAY"),
            ("FREQ=MONTHLY;BYMONTH=13", "BYMONTH"),
            ("FREQ=MONTHLY;BYMONTH=", "BYMONTH"),
            ("FREQ=WEEKLY;WKST=XX", "WKST"),
            ("FREQ=MONTHLY;JUNK", "KEY=VALUE"),
            ("FREQ=DAILY;UNTIL=2026-02-28t01:00", "UNTIL"),
        )
    ] + [
        Case(
            f"temporal key group: {key}",
            f"{'[x]' if key == 'done' else '[ ]'} T title {key}:invalid",
            core=(("warning", code, 1, None),),
            diagnostic_keys=(key,),
        )
        for keys, code in (
            (DATE_KEYS, "W201"),
            (DATETIME_KEYS, "W202"),
            (DATE_OR_DATETIME_KEYS, "W203"),
            (TIME_OR_DATETIME_KEYS, "W204"),
        )
        for key in keys
    ] + [
        Case(
            f"built-in field expects text: {key}",
            f"{'[x]' if key == 'done' else '[ ]'} T title {key}:json<< [null,1,true] >>",
            core=(("error", "E025", 1, None),)
                 + ((("warning", "W215", 1, None),) * 3 if key in REFERENCE_KEYS else ()),
            # JS skips reference lookups for non-text values.
            js=(("error", "detail-expects-text", 1),),
            diagnostic_keys=(key,),
        )
        for key in KNOWN_KEYS if key != "requires"
    ]


def parse_js(inputs):
    run = subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            "import {readFileSync} from 'node:fs';"
            "import {parse, diagnosticContract} from './contrib/lifetxt-js-check/parser.mjs';"
            "console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(text => {"
            "const result = parse(text); result.diagnostics = result.diagnostics.map(d => ({...d, ..."
            "Object.fromEntries(Object.entries(diagnosticContract(d)).map(([k,v]) => [k === 'code' ? 'coreCode' : k,v]))})); return result;})));",
        ],
        input=json.dumps(inputs),
        stdout=subprocess.PIPE,
        encoding="utf-8",
        check=True,
    )
    return json.loads(run.stdout)


def text_diagnostic_headers(text):
    return [
        line for line in text.splitlines()
        if re.match(r"^.*:\d+(?::\d+)?  (?:ERROR|WARNING|UNSUPPORTED) [A-Z]+\d+  ", line)
    ]


class CoreComparisonTests(unittest.TestCase):
    def test_records_and_diagnostics(self):
        self.check_cases(cases())

    def test_cli_filters_formats_and_exit_codes_match_core(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            source = Path(directory) / "life.txt"
            source.write_text(
                '[ ] T A id:x ref:missing due:bad custom:value title:"bad\\q"\n'
                '[ ] T B id:x\n',
                encoding="utf-8",
            )

            def run_core(*options):
                return subprocess.run(
                    [sys.executable, "-m", "lifetxt", "check", "--no-files", *options, str(source)],
                    capture_output=True, encoding="utf-8",
                )

            def run_js(*options):
                return subprocess.run(
                    ["node", checker, "--no-files", *options, str(source)],
                    capture_output=True, encoding="utf-8",
                )

            core = run_core("--format", "json")
            js = run_js("--format", "json")
            self.assertEqual(core.returncode, 0, core.stderr)
            self.assertEqual(js.returncode, core.returncode, js.stderr)
            self.assertEqual(json.loads(js.stdout), json.loads(core.stdout))
            self.assertEqual(
                [row["code"] for row in json.loads(js.stdout)],
                ["W005", "W203", "W106", "W106", "W213", "W215"],
            )

            for options in (
                ("--severity", "error"),
                ("--code", "W213", "--category", "id"),
                ("--ignore", "W213"),
                ("--severity", "warning", "--ignore", "W203,W215"),
            ):
                with self.subTest(options=options):
                    core = run_core("--format", "json", *options)
                    js = run_js("--format", "json", *options)
                    self.assertEqual(js.returncode, core.returncode, js.stderr)
                    self.assertEqual(json.loads(js.stdout), json.loads(core.stdout))

            core = run_core("--format", "sarif")
            js = run_js("--format", "sarif")
            self.assertEqual(js.returncode, core.returncode, js.stderr)
            self.assertEqual(json.loads(js.stdout), json.loads(core.stdout))

            for options, expected in (
                (("--warnings-as-errors",), 1),
                (("--severity", "unknown"), 1),
                (("--category", "unknown"), 1),
                (("--format", "yaml"), 2),
            ):
                with self.subTest(options=options):
                    core = run_core(*options)
                    js = run_js(*options)
                    self.assertEqual(core.returncode, expected, core.stderr)
                    self.assertEqual(js.returncode, expected, js.stderr)

    def test_cli_stdin_and_resource_boundaries_match_core(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            large = root / "large.txt"
            large.write_text("# " + "x" * 20_000 + "\n", encoding="utf-8")
            large_config = root / "large-config.json"
            large_config.write_text('{"padding":"' + "x" * 20_000 + '"}', encoding="utf-8")
            many_diagnostics = root / "many.txt"
            many_diagnostics.write_text("[ ] T Task custom:value\n" * 120, encoding="utf-8")
            files = [root / f"item-{index}.txt" for index in range(65)]
            for path in files:
                path.write_text("[ ] T Item\n", encoding="utf-8")

            for paths in ([str(large)], [str(many_diagnostics)], [str(path) for path in files]):
                with self.subTest(file_count=len(paths), path=paths[0]):
                    core = subprocess.run(
                        [sys.executable, "-m", "lifetxt", "check", "--no-files", "--format", "json", *paths],
                        capture_output=True, encoding="utf-8",
                    )
                    js = subprocess.run(
                        ["node", checker, "--no-files", "--format", "json", *paths],
                        capture_output=True, encoding="utf-8",
                    )
                    self.assertEqual(js.returncode, core.returncode, js.stderr)
                    self.assertEqual(json.loads(js.stdout), json.loads(core.stdout))

            for command in (
                [sys.executable, "-m", "lifetxt", "check", "--no-files", "--format", "json", "--config", str(large_config), str(large)],
                ["node", checker, "--no-files", "--format", "json", "--config", str(large_config), str(large)],
            ):
                result = subprocess.run(command, capture_output=True, encoding="utf-8")
                if command[0] == "node":
                    large_config_js = result
                else:
                    large_config_core = result
            self.assertEqual(large_config_js.returncode, large_config_core.returncode)
            self.assertEqual(json.loads(large_config_js.stdout), json.loads(large_config_core.stdout))

            stdin = "[ ] T stdin due:bad\n"
            core = subprocess.run(
                [sys.executable, "-m", "lifetxt", "check", "--no-files", "--format", "json"],
                input=stdin, capture_output=True, encoding="utf-8",
            )
            js = subprocess.run(
                ["node", checker, "--no-files", "--format", "json"],
                input=stdin, capture_output=True, encoding="utf-8",
            )
            self.assertEqual(js.returncode, core.returncode, js.stderr)
            self.assertEqual(json.loads(js.stdout), json.loads(core.stdout))

            invalid_bytes = subprocess.run(
                ["node", checker, "--no-files"], input=b"\xff", capture_output=True,
            )
            core_invalid_bytes = subprocess.run(
                [sys.executable, "-m", "lifetxt", "check", "--no-files"],
                input=b"\xff", capture_output=True,
            )
            self.assertEqual(invalid_bytes.returncode, core_invalid_bytes.returncode)
            self.assertEqual(invalid_bytes.stdout, b"")

    def test_generic_custom_field_config_matches_core(self):
        fixtures = [
            (
                "enum, applicability, and required typed values",
                "[N] N Valid project:home energy:calm score:4\n"
                "[N] N Invalid project:home energy:storm energy:calm score:9\n"
                "[N] N Missing project:home energy:calm\n"
                "[ ] T Out-of-kind project:home energy:storm\n"
                "[N] N Out-of-project project:work energy:storm\n"
                "[ ] T Ticket record:ticket energy:storm\n",
                {"custom_fields": {
                    "energy": {"type": "enum", "values": ["calm"], "kinds": ["N"], "projects": ["home"]},
                    "score": {"type": "integer", "minimum": 1, "maximum": 5, "required": True, "kinds": ["N"]},
                }},
            ),
            (
                "registry definition diagnostics",
                "[ ] T Item\n",
                {"custom_fields": {"due": {"type": "string"}, "bad": {"type": "unknown", "privacy": "secret"}}},
            ),
            (
                "string, boolean, date, datetime, duration, number, and enum values",
                "[N] N Valid label:ok enabled:yes day:2024-02-29 moment:2024-02-29T10:00 duration:30m ratio:1_2.5e-1 choice:yes\n"
                "[N] N Date-only label:okay moment:2024-02-29\n"
                "[N] N Offset-datetime label:okay moment:2024-02-29T10:00+0900\n"
                "[N] N Invalid label:A enabled:maybe day:2024-02-30 moment:2024-02-30T10:00 duration:soon ratio:Infinity choice:no\n",
                {"custom_fields": {
                    "label": {"type": "string", "min_length": 2, "max_length": 4, "pattern": "^[a-z]+$"},
                    "enabled": "boolean",
                    "day": "date",
                    "moment": "datetime",
                    "duration": "duration",
                    "ratio": {"type": "number", "minimum": 0, "maximum": 2},
                    "choice": {"type": "enum", "values": ["yes"]},
                }},
            ),
        ]
        for name, text, config in fixtures:
            with self.subTest(case=name):
                from lifetxt._legacy_bootstrap import bootstrap
                bootstrap()
                items, core_diagnostics = parse_text(text)
                core_diagnostics = generic_custom_field_diagnostics(items, core_diagnostics, config)
                expected = tuple(
                    (d.severity, d.code, d.line, getattr(d, "field", None),
                     (d.message, d.source, d.hint) if d.code.startswith("CF") else None)
                    for d in core_diagnostics
                )
                run = subprocess.run(
                    [
                        "node", "--input-type=module", "-e",
                        "import {readFileSync} from 'node:fs';"
                        "import {parse} from './contrib/lifetxt-js-check/parser.mjs';"
                        "const x=JSON.parse(readFileSync(0,'utf8'));"
                        "console.log(JSON.stringify(parse(x.text,{customFields:x.config.custom_fields}).diagnostics));",
                    ],
                    input=json.dumps({"text": text, "config": config}),
                    stdout=subprocess.PIPE,
                    encoding="utf-8",
                    check=True,
                )
                actual = tuple(
                    (d["severity"], CORE_CODES.get(d["code"], d["code"]), d.get("line"), d.get("field"),
                     (d.get("message"), d.get("source"), d.get("hint"))
                     if CORE_CODES.get(d["code"], d["code"]).startswith("CF") else None)
                    for d in json.loads(run.stdout)
                )
                self.assertEqual(actual, expected)

        with TemporaryDirectory() as directory:
            config_path = Path(directory) / "lifetxt.json"
            input_path = Path(directory) / "life.txt"
            config_path.write_text(json.dumps({"custom_fields": {
                "energy": {"type": "enum", "values": ["calm"]},
            }}), encoding="utf-8")
            input_path.write_text("[N] N Note energy:storm\n", encoding="utf-8")
            run = subprocess.run(
                ["node", "contrib/lifetxt-js-check/check.mjs", "--config", str(config_path), str(input_path)],
                capture_output=True,
                encoding="utf-8",
            )
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertIn("CF006", run.stdout)

    def test_cli_checks_multiple_files_with_core_locations(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            first = Path(directory) / "first file.txt"
            second = Path(directory) / "second file.txt"
            first.write_text(
                "[ ] T A id:a depends_on:b\n  [ ] T Child id:child\n[ ] T First id:dup\n",
                encoding="utf-8",
            )
            second.write_text(
                "  [ ] T B id:b depends_on:a\n[ ] T Second id:dup\n"
                "[ ] T Bad due:invalid ref:missing\n",
                encoding="utf-8",
            )
            paths = [str(first), str(second)]
            core = subprocess.run(
                [sys.executable, "-m", "lifetxt", "check", "--no-files", "--format", "json", *paths],
                capture_output=True, encoding="utf-8", check=True,
            )
            js = subprocess.run(
                ["node", checker, *paths], capture_output=True, encoding="utf-8", check=True,
            )
            expected = [
                (row["source"], row["line"], row.get("column"), row["severity"], row["code"])
                for row in json.loads(core.stdout)
            ]
            self.assertEqual(len(expected), 5)
            lines = text_diagnostic_headers(js.stdout)
            prefixes = [
                f"{source}:{line}{f':{column}' if column is not None else ''}  {severity.upper()} {code}  "
                for source, line, column, severity, code in expected
            ]
            self.assertEqual(len(lines), len(prefixes))
            for line, prefix in zip(lines, prefixes):
                self.assertTrue(line.startswith(prefix), line)
            self.assertIn(f"first seen at {paths[0]}:3", js.stdout)

            second.write_bytes(b"\xff")
            invalid = subprocess.run(
                ["node", checker, *paths], capture_output=True, encoding="utf-8",
            )
            self.assertEqual(invalid.returncode, 1)
            self.assertEqual(invalid.stdout, "")
            self.assertIn(json.dumps(paths[1]), invalid.stderr)

    def test_cli_configured_id_key_matches_core(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            first = Path(directory) / "first.txt"
            second = Path(directory) / "second.txt"
            first.write_text(
                "[x] T Parent uid:root id:p done:2026-11-01\n"
                "  [ ] T Child uid:child\n[ ] T Dup uid:dup\n",
                encoding="utf-8",
            )
            second.write_text(
                "[ ] T Lookup uid:lookup id:p ref:child requires:root=done\n"
                "[ ] T Dup uid:dup\n",
                encoding="utf-8",
            )
            paths = [str(first), str(second)]
            options = ["--config", str(config)]
            for settings in (
                {"ids": {"key": "uid"}, "api": {"id_key": "source"}},
                {"ids": {"key": ""}, "api": {"id_key": "uid"}},
            ):
                with self.subTest(config=settings):
                    config.write_text(json.dumps(settings), encoding="utf-8-sig")
                    core = subprocess.run(
                        [sys.executable, "-m", "lifetxt", *options,
                         "check", "--no-files", "--format", "json", *paths],
                        capture_output=True, encoding="utf-8", check=True,
                    )
                    rows = json.loads(core.stdout)
                    self.assertEqual(
                        [(row["severity"], row["code"], row["line"]) for row in rows],
                        [("warning", "W213", 2), ("warning", "W225", 1)],
                    )
                    js = subprocess.run(
                        ["node", checker, *options, *paths],
                        capture_output=True, encoding="utf-8", check=True,
                    )
                    self.assertEqual(js.stderr, "")
                    headers = text_diagnostic_headers(js.stdout)
                    self.assertEqual(len(headers), 2)
                    self.assertTrue(headers[0].startswith(
                        f"{paths[1]}:2  WARNING W213  Duplicate uid:dup; first seen at {paths[0]}:3."
                    ))
                    self.assertTrue(headers[1].startswith(f"{paths[0]}:1  WARNING W225  "))

            config.write_text("[]", encoding="utf-8")
            invalid = subprocess.run(
                ["node", checker, *options, *paths], capture_output=True, encoding="utf-8",
            )
            self.assertEqual(invalid.returncode, 1)
            self.assertEqual(invalid.stdout, "")
            self.assertIn("Expected a JSON object", invalid.stderr)

    def test_cli_checks_attachment_metadata_against_each_input(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "inbox" / "inbox.txt"
            second = root / "archive" / "archive.txt"
            first.parent.mkdir()
            second.parent.mkdir()
            (first.parent / "photos").mkdir()
            (first.parent / "note#sha256=section.txt").write_bytes(b"\xff")
            first.write_text(
                "[ ] T Note file:note#sha256=section.txt#sha256=abcd dir:photos\n"
                "[ ] T Wrong-kind file:photos dir:note#sha256=section.txt#sha256=abcd\n",
                encoding="utf-8",
            )
            second.write_text(
                "[ ] T Missing file:note#sha256=section.txt#sha256=abcd dir:photos\n"
                "[ ] T Invalid file:note#sha256=bad-hash dir:#sha256=abc\n",
                encoding="utf-8",
            )
            paths = [str(first), str(second)]
            config = root / "config.json"
            config.write_text("{}", encoding="utf-8")
            options = ["--config", str(config)]
            core = subprocess.run(
                [sys.executable, "-m", "lifetxt", *options,
                 "check", "--format", "json", *paths],
                check=True, capture_output=True, encoding="utf-8",
            )
            expected = [
                (first, 2, "W403", "attachment-wrong-type", "file"),
                (first, 2, "W403", "attachment-wrong-type", "dir"),
                (second, 1, "W401", "attachment-missing", "file"),
                (second, 1, "W401", "attachment-missing", "dir"),
                (second, 2, "W407", "attachment-invalid-value", "file"),
                (second, 2, "W407", "attachment-invalid-value", "dir"),
            ]
            self.assertEqual(
                [(d["severity"], d["line"], d["code"]) for d in json.loads(core.stdout)],
                [("warning", line, code) for _, line, code, _, _ in expected],
            )
            checked = subprocess.run(
                ["node", checker, "--check-files", *options, *paths],
                check=True, cwd=root, capture_output=True, encoding="utf-8",
            )
            lines = text_diagnostic_headers(checked.stdout)
            self.assertEqual(len(lines), len(expected))
            for line, (path, number, _, code, key) in zip(lines, expected):
                code = DIAGNOSTIC_MAP[code]["code"]
                self.assertTrue(
                    line.startswith(f"{path}:{number}  WARNING {code}  "),
                    line,
                )

            unchecked = subprocess.run(
                ["node", checker, *options, *paths],
                check=True, capture_output=True, encoding="utf-8",
            )
            self.assertNotIn("attachment-", unchecked.stdout)

            single = subprocess.run(
                ["node", checker, "--check-files", str(first)],
                check=True, cwd=root, capture_output=True, encoding="utf-8",
            )
            self.assertIn(f"{first}:2  WARNING W403  ", single.stdout)
            self.assertNotIn("attachment-missing", single.stdout)

    def test_cli_verifies_file_hashes_against_core(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            config.write_text("{}", encoding="utf-8")
            for name in ("first", "second"):
                (root / name).mkdir()
            first = root / "first" / "inbox.txt"
            second = root / "second" / "archive.txt"
            original = bytes(range(256)) * 600
            digest = sha256(original).hexdigest()
            (first.parent / "data.bin").write_bytes(original)
            (second.parent / "data.bin").write_bytes(b"changed")
            first.write_text(
                f"[ ] T Match file:data.bin#sha256={digest[:16].upper()} "
                f"file:data.bin#sha256={digest} file:data.bin\n", encoding="utf-8",
            )
            second.write_text(
                f"[ ] T Changed file:data.bin#sha256={digest[:16]}\n", encoding="utf-8",
            )
            paths = [str(first), str(second)]
            options = ["--config", str(config)]
            core = subprocess.run(
                [sys.executable, "-m", "lifetxt", *options,
                 "check", "--verify-files", "--format", "json", *paths],
                check=True, capture_output=True, encoding="utf-8",
            )
            self.assertEqual(
                [(d["severity"], d["line"], d["code"]) for d in json.loads(core.stdout)],
                [("warning", 1, "W402")],
            )
            checked = subprocess.run(
                ["node", checker, "--verify-files", *options, *paths],
                check=True, capture_output=True, encoding="utf-8",
            )
            self.assertIn(f"{second}:1  WARNING W402  ", checked.stdout)
            self.assertIn(sha256(b"changed").hexdigest()[:16], checked.stdout)
            self.assertEqual(len(text_diagnostic_headers(checked.stdout)), 1)
            metadata = subprocess.run(
                ["node", checker, "--check-files", *options, *paths],
                check=True, capture_output=True, encoding="utf-8",
            )
            self.assertNotIn("attachment-", metadata.stdout)

    def test_cli_verifies_directory_hashes_against_core(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            tree = root / "assets"
            (tree / "nested").mkdir(parents=True)
            (tree / ".git").mkdir()
            (root / "empty").mkdir()
            (tree / "nested/ä.txt").write_bytes(b"nested")
            (tree / "𐀀.txt").write_bytes(b"supplementary")
            (tree / "Ａ.txt").write_bytes(b"fullwidth")
            (tree / ".git/ignored").write_bytes(b"ignored")
            # Core includes links to files and does not walk directory links.
            try:
                (tree / "file-link").symlink_to(tree / "Ａ.txt")
                (tree / "dir-link").symlink_to(tree, target_is_directory=True)
            except OSError:
                pass
            digest = hash_directory(tree, length=64)
            empty = sha256(b"").hexdigest()
            source = root / "inbox.txt"
            source.write_text(
                f"[ ] T Match dir:assets#sha256={digest[:16].upper()} dir:assets#sha256={digest} "
                f"dir:empty#sha256={empty}\n"
                "[ ] T Changed dir:assets#sha256=0000\n"
                "[ ] T Over-limit dir:large#sha256=0000\n",
                encoding="utf-8",
            )
            (root / "large").mkdir()
            with (root / "large/sparse.bin").open("wb") as large:
                large.truncate(200 * 1024 * 1024 + 1)
            (root / "many").mkdir()
            for i in range(2001):
                (root / "many" / str(i)).touch()
            with source.open("a", encoding="utf-8") as stream:
                stream.write("[ ] T Too-many dir:many#sha256=0000\n")
            config = root / "config.json"
            config.write_text("{}", encoding="utf-8")
            options = ["--config", str(config)]
            core = subprocess.run(
                [sys.executable, "-m", "lifetxt", *options,
                 "check", "--verify-files", "--format", "json", str(source)],
                check=True, cwd=root, env={**os.environ, "PYTHONPATH": str(checker.parents[2])},
                capture_output=True, encoding="utf-8",
            )
            self.assertEqual(
                [(d["severity"], d["line"], d["code"]) for d in json.loads(core.stdout)],
                [("warning", 2, "W402"), ("warning", 3, "W407"), ("warning", 4, "W407")],
            )
            checked = subprocess.run(
                ["node", checker, "--verify-files", *options, str(source)],
                check=True, capture_output=True, encoding="utf-8",
            )
            lines = text_diagnostic_headers(checked.stdout)
            self.assertEqual(len(lines), 3)
            self.assertTrue(lines[0].startswith(f"{source}:2  WARNING W402  "))
            self.assertTrue(lines[1].startswith(f"{source}:3  WARNING W407  "))
            self.assertTrue(lines[2].startswith(f"{source}:4  WARNING W407  "))

    def test_cli_attachment_settings_and_portability_against_core(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            tree = root / "assets"
            tree.mkdir()
            (tree / "readme.txt").write_bytes(b"a")
            (tree / "ignore.tmp").write_bytes(b"ignored")
            (tree / "ignore2.tmp").write_bytes(b"ignored")
            (root / "large").mkdir()
            (root / "large/blob").write_bytes(b"ab")
            (root / "many").mkdir()
            (root / "many/a").touch()
            (root / "many/b").touch()
            digest = hash_directory(tree, ignores=["ignore.tmp", "ignore2.tmp"])
            source = root / "inbox.txt"
            backslash = json.dumps(r"assets\readme.txt")
            absolute = json.dumps((tree / "readme.txt").as_posix())
            source.write_text(
                f"[ ] T Match dir:assets#sha256={digest}\n"
                "[ ] T Over-bytes dir:large#sha256=0000\n"
                "[ ] T Over-count dir:many#sha256=0000\n"
                f"[ ] T Separators file:{backslash}\n"
                f"[ ] T Absolute file:{absolute}\n"
                '[ ] T Missing file:"décomposed."\n'
                "[ ] T Case file:assets/README.txt\n",
                encoding="utf-8",
            )
            for ignore in ("ignore.tmp, ignore2.tmp", ["ignore.tmp", "ignore2.tmp"]):
                with self.subTest(ignore=ignore):
                    config.write_text(json.dumps({
                        "attachments": {"ignore": ignore, "max_files": "1", "max_bytes": 1},
                    }), encoding="utf-8")
                    options = ["--config", str(config)]
                    core = subprocess.run(
                        [sys.executable, "-m", "lifetxt", *options, "check",
                         "--verify-files", "--format", "json", str(source)],
                        check=True, cwd=root,
                        env={**os.environ, "PYTHONPATH": str(checker.parents[2])},
                        capture_output=True, encoding="utf-8",
                    )
                    rows = json.loads(core.stdout)
                    self.assertEqual(
                        [(d["line"], d["code"]) for d in rows],
                        [(2, "W407"), (3, "W407"), (4, "W404"), (5, "W404"),
                         (6, "W401"), (6, "W404"), (6, "W404"),
                         (7, "W405" if (tree / "README.txt").exists() else "W401")],
                    )
                    js = subprocess.run(
                        ["node", checker, "--verify-files", *options, str(source)],
                        check=True, capture_output=True, encoding="utf-8",
                    )
                    lines = text_diagnostic_headers(js.stdout)
                    self.assertEqual(len(lines), len(rows))
                    for actual, expected in zip(lines, rows):
                        prefix = f"{source}:{expected['line']}  {expected['severity'].upper()} {expected['code']}  "
                        self.assertTrue(actual.startswith(prefix), actual)
                    self.assertIn("More than 1 bytes", lines[0])
                    self.assertIn("More than 1 files", lines[1])

    def test_cli_combines_configured_references_and_attachment_diagnostics(self):
        checker = Path("contrib/lifetxt-js-check/check.mjs").resolve()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "inbox/assets"
            archive = root / "archive"
            assets.mkdir(parents=True)
            archive.mkdir()
            (assets / "report.txt").write_bytes(b"a")
            (assets / "cache.tmp").write_bytes(b"ignored")
            (archive / "report.txt").write_bytes(b"b")
            config = root / "settings.json"
            config.write_text(json.dumps({
                "ids": {"key": "uid"},
                "attachments": {"ignore": ["cache.tmp"], "max_files": 1, "max_bytes": 1},
            }), encoding="utf-8")
            tree_digest = hash_directory(assets, ignores=["cache.tmp"])
            first = root / "inbox/main.life.txt"
            second = archive / "log.life.txt"
            first.write_text(
                f"[ ] T Root uid:root dir:assets#sha256={tree_digest}\n"
                "  [ ] T Child uid:child\n", encoding="utf-8",
            )
            second.write_text(
                "# Header\n"
                f"[ ] T Link uid:link ref:child requires:root=done file:report.txt#sha256={sha256(b'a').hexdigest()[:16]}\n"
                "[ ] T Lost ref:missing\n"
                "[ ] T Typed owner:json<< true >>\n",
                encoding="utf-8",
            )
            options = ["--config", str(config)]
            paths = [str(first), str(second)]
            for verify in (False, True):
                with self.subTest(verify=verify):
                    core_flag = "--verify-files" if verify else "--no-files"
                    js_flags = ["--verify-files"] if verify else []
                    core = subprocess.run(
                        [sys.executable, "-m", "lifetxt", *options, "check", core_flag,
                         "--format", "json", *paths],
                        capture_output=True, encoding="utf-8",
                    )
                    js = subprocess.run(
                        ["node", checker, *options, *js_flags, *paths],
                        capture_output=True, encoding="utf-8",
                    )
                    self.assertEqual(core.returncode, 1, core.stderr or core.stdout)
                    self.assertEqual(js.returncode, 1, js.stderr or js.stdout)
                    rows = json.loads(core.stdout)
                    expected = [
                        (str(second), 4, "error", "E025"),
                        (str(second), 3, "warning", "W215"),
                    ]
                    if verify:
                        expected.append((None, 2, "warning", "W402"))
                    self.assertEqual(
                        [(d.get("source"), d["line"], d["severity"], d["code"]) for d in rows],
                        expected,
                    )
                    lines = text_diagnostic_headers(js.stdout)
                    self.assertEqual(len(lines), len(rows))
                    for actual, (source, line, severity, code) in zip(lines, expected):
                        js_code = code
                        # Core omits the attachment source. JS still reports its file.
                        filename = source or str(second)
                        self.assertTrue(actual.startswith(f"{filename}:{line}  {severity.upper()} {js_code}  "), actual)

    @unittest.skipUnless(hasattr(time, "tzset"), "requires a configurable local timezone")
    def test_event_ranges_use_core_local_wall_clock(self):
        # The same input has different ordering in UTC and during the New York
        # fall-back hour. Scope the timezone change to these fixtures.
        mixed = "[ ] E title from:2026-02-01T08:00 to:2026-02-01T12:30Z"
        fold = "[ ] E title from:2026-11-01T01:55:00.000001-0400 to:2026-11-01T01:10-05:00"
        equal = "[ ] E title from:2026-02-01T09:00+0900 to:2026-02-01T00:00Z"
        for zone in ("UTC", "America/New_York"):
            expected = (("warning", "W206", 1, None),) if zone == "America/New_York" else ()
            keys = ("to",) if expected else ()
            try:
                with patch.dict(os.environ, {"TZ": zone}):
                    time.tzset()
                    self.check_cases([
                        Case(f"{zone}: mixed offsets", mixed, core=expected, diagnostic_keys=keys),
                        Case(f"{zone}: fall-back hour", fold, core=expected, diagnostic_keys=keys),
                        Case(f"{zone}: equal instants", equal),
                    ])
            finally:
                time.tzset()

    def check_cases(self, fixtures):
        js_results = parse_js([case.text for case in fixtures])
        self.assertEqual(len(js_results), len(fixtures))
        for case, js in zip(fixtures, js_results, strict=True):
            core, diagnostics = parse_text(case.text)
            core_diagnostics = tuple(
                (d.severity, d.code, d.line, d.column) for d in diagnostics
            )
            core_locations = tuple(
                (d.line, d.column, d.to_dict().get("span")) for d in diagnostics
            )
            if case.check_cli:
                # The full CLI adds W225 and initializes legacy compatibility
                # hooks. Run it separately from the direct Core fixtures.
                run = subprocess.run(
                    [sys.executable, "-m", "lifetxt", "check", "--no-files", "--format", "json", "-"],
                    input=case.text, capture_output=True, encoding="utf-8", check=True,
                )
                core_diagnostics = tuple(
                    (d["severity"], d["code"], d.get("line"), d.get("column"))
                    for d in json.loads(run.stdout)
                )
                core_locations = tuple(
                    (d.get("line"), d.get("column"), d.get("span"))
                    for d in json.loads(run.stdout)
                )
            js_diagnostics = tuple(
                (d["severity"], d["code"], d["line"]) for d in js["diagnostics"]
            )
            expected_js = case.expected_js()
            expected_items = [
                {
                    "line": item.line,
                    "indent": item.indent,
                    "status": item.status,
                    "type": item.kind,
                    "title": item.title,
                    "details": [[key, values] for key, values in item.details.items()],
                }
                for item in core
            ]
            with self.subTest(case=case.name, check="Python Core diagnostics"):
                self.assertEqual(core_diagnostics, case.core)
            with self.subTest(case=case.name, check="JS diagnostics"):
                self.assertEqual(js_diagnostics, expected_js)
                unmatched_core = list(zip(core_diagnostics, core_locations, strict=True))
                for diagnostic in js["diagnostics"]:
                    core_code = diagnostic.get("coreCode")
                    match_index = next((
                        index for index, ((severity, code, line, _column), _location)
                        in enumerate(unmatched_core)
                        if severity == diagnostic["severity"]
                        and code == core_code
                        and line == diagnostic.get("line")
                    ), None)
                    if match_index is None:
                        # Documented JS-only/incomplete compatibility cases have
                        # no Core row whose source location can be compared.
                        continue
                    _identity, expected_location = unmatched_core.pop(match_index)
                    self.assertEqual(
                        (diagnostic.get("line"), diagnostic.get("column"), diagnostic.get("span")),
                        expected_location,
                    )
                self.assertEqual(
                    tuple(d["coreCode"] for d in js["diagnostics"]),
                    tuple(
                        ({
                            "parent": "W217", "depends_on": "W227", "duplicate_of": "W228",
                            "replaced_by": "W229", "follows": "W230", "realizes": "W231",
                        }.get(diagnostic.get("key"), "W217")
                         if code == "reference-cycle"
                         else DIAGNOSTIC_MAP.get(code, {"code": code})["code"])
                        for (_, code, _), diagnostic in zip(expected_js, js["diagnostics"], strict=True)
                    ),
                )
                self.assertEqual(
                    tuple(d["category"] for d in js["diagnostics"]),
                    tuple(DIAGNOSTIC_MAP.get(code, {"category": "semantic"})["category"]
                          for _, code, _ in expected_js),
                )
                self.assertEqual(
                    tuple(d["key"] for d in js["diagnostics"] if "key" in d),
                    case.diagnostic_keys,
                )
                self.assertEqual(
                    tuple(d["part"] for d in js["diagnostics"] if "part" in d),
                    case.diagnostic_parts,
                )
                self.assertEqual(
                    tuple((d["value"], d["firstLine"]) for d in js["diagnostics"]
                          if "firstLine" in d),
                    case.duplicate_ids,
                )
                self.assertEqual(
                    tuple(d["value"] for d in js["diagnostics"]
                          if "value" in d and "firstLine" not in d),
                    case.reference_targets,
                )
                self.assertEqual(
                    tuple(tuple(d["path"]) for d in js["diagnostics"] if "path" in d),
                    case.cycle_paths,
                )
                self.assertEqual(
                    tuple(d["childCount"] for d in js["diagnostics"] if "childCount" in d),
                    case.child_counts,
                )
                self.assertEqual(js["diagnosticCount"], len(expected_js))
                severities = {severity for severity, _, _ in expected_js}
                self.assertEqual(js["hasErrors"], "error" in severities)
                self.assertEqual(js["incomplete"], "unsupported" in severities)
            with self.subTest(case=case.name, check="parsed records"):
                if case.same_items:
                    self.assertEqual(js["items"], expected_items)
                else:
                    self.assertNotEqual(
                        js["items"], expected_items, "Remove the resolved record gap."
                    )


if __name__ == "__main__":
    unittest.main()
