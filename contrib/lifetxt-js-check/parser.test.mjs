import assert from 'node:assert/strict';
import { test } from 'node:test';
import diagnosticMap from './diagnostic-map.mjs';
import diagnosticMapJson from './diagnostic-map.json' with { type: 'json' };
import { diagnosticContract, parse, parseCheckerConfig, parseDocuments } from './parser.mjs';

test('browser diagnostic module matches the canonical JSON mapping', () => {
    assert.deepEqual(diagnosticMap, diagnosticMapJson);
});

test('maps shared diagnostics to Python Core codes and categories', () => {
    assert.deepEqual(diagnosticContract({ code: 'duplicate-id' }), {
        code: 'W213', category: 'id',
    });
    assert.deepEqual(diagnosticContract({ code: 'invalid-date' }), {
        code: 'W201', category: 'time',
    });
    assert.deepEqual(diagnosticContract({ code: 'missing-reference' }), {
        code: 'W215', category: 'reference',
    });
    for (const [key, code] of [
        ['parent', 'W217'], ['depends_on', 'W227'], ['duplicate_of', 'W228'],
        ['replaced_by', 'W229'], ['follows', 'W230'], ['realizes', 'W231'],
    ]) {
        assert.deepEqual(diagnosticContract({ code: 'reference-cycle', key }), {
            code, category: 'reference',
        });
    }
});

test('recognizes every Format 1 status and type', () => {
    for (const status of ['[ ]', '[/]', '[x]', '[-]', '[>]', '[?]', '[N]']) {
        for (const type of 'TEDRHNSMJ') {
            const result = parse(`${status} ${type} title`);
            assert.equal(result.items[0].status, status);
            assert.equal(result.items[0].type, type);
            assert.equal(result.hasErrors, type === 'S' || type === 'M');
        }
    }
});

test('preserves Unicode, repeated and special keys, and body text', () => {
    const text = '\uFEFF#! format_version: 1\r\n# note\r  [N] N "日本語😀 \\"引用\\"" ' +
        'custom:"A B" custom:C __proto__:safe body:Start\n  | 続き\n|Last';
    const result = parse(text);
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'indent-no-parent', line: 3, column: 3 },
        { severity: 'warning', code: 'custom-detail-key', line: 3, key: 'custom' },
        { severity: 'warning', code: 'detail-key-style', line: 3, key: '__proto__' },
        { severity: 'warning', code: 'custom-detail-key', line: 3, key: '__proto__' },
    ]);
    assert.deepEqual(result.items, [{
        line: 3, indent: 2, status: '[N]', type: 'N', title: '日本語😀 "引用"',
        details: [['custom', ['A B', 'C']], ['__proto__', ['safe']], ['body', ['Start\n続き\nLast']]],
    }]);
});

test('reports bounded syntax errors with physical line numbers', () => {
    const cases = [
        ['[z] T title', 'invalid-item-start'],
        ['[ ] Q title', 'invalid-item-start'],
        ['[ ] T title tag=value', 'invalid-detail'],
        ['[ ] T title tag:', 'invalid-bare-value'],
        ['[ ] T title tag:"bad', 'unclosed-quote'],
        ['[ ] T "title"tag:value', 'quoted-value-separator'],
        ['[ ] T\ttitle', 'tab-in-item'],
        ['| orphan', 'orphan-body'],
        ['[N] N title body:a body:b\n| ambiguous', 'ambiguous-body'],
    ];
    for (const [input, code] of cases) {
        const result = parse('# comment\n' + input);
        assert.equal(result.hasErrors, true, input);
        assert.equal(result.diagnostics[0].code, code, input);
        assert.equal(result.diagnostics[0].line, input.includes('\n') ? 3 : 2, input);
    }
});

test('joins physical lines before parsing and attaches subsequent body lines', () => {
    const result = parse([
        '[ ] T "long\\  ',
        '  title" \\ ',
        ' tag:a',
        ' | body',
        '[ ] T next',
    ].join('\r\n'));
    assert.deepEqual(result.diagnostics, []);
    assert.equal(result.incomplete, false);
    assert.deepEqual(result.items, [
        {
            line: 1, indent: 0, status: '[ ]', type: 'T', title: 'longtitle',
            details: [['tag', ['a']], ['body', ['body']]],
        },
        { line: 5, indent: 0, status: '[ ]', type: 'T', title: 'next', details: [] },
    ]);
});

test('reports malformed joins at the affected physical line', () => {
    const nextLineIsBody = parse('[ ] T title\\\n  |body\n[ ] T next');
    assert.deepEqual(nextLineIsBody.diagnostics, [
        {
            severity: 'error', code: 'line-join-into-body', line: 2, column: 1,
            span: { start: { line: 2, column: 1 }, end: { line: 2, column: 6 } },
        },
    ]);
    assert.equal(nextLineIsBody.items[1].line, 3);

    for (const ending of ['', '\n', '\r\n', '\r', '\u2028']) {
        const text = '[ ] T title \\\n tag:a\\ ';
        const result = parse(text + ending);
        assert.deepEqual(result.diagnostics, [
            {
                severity: 'error', code: 'dangling-line-join', line: 2, column: 6,
                span: { start: { line: 2, column: 6 }, end: { line: 2, column: 7 } },
            },
        ]);
        assert.equal(result.hasErrors, true);
        assert.equal(result.incomplete, false);
        assert.deepEqual(parse(text + ending + '\n\n').diagnostics, []);
    }
});

test('reads multiline JSON details and keeps JSON string delimiters literal', () => {
    const result = parse([
        '[ ] T title tag:first options:json<<',
        '\t{"text":"embedded >> marker","list":[null,{"same":true}]}',
        '>> tag:json<< ["second","third"] >> empty:json<< [] >>',
        '[ ] T next',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'custom-detail-key', line: 1, key: 'options' },
        { severity: 'warning', code: 'custom-detail-key', line: 1, key: 'empty' },
    ]);
    assert.deepEqual(result.items[0].details, [
        ['tag', ['first', 'second', 'third']],
        ['options', [{ text: 'embedded >> marker', list: [null, { same: true }] }]],
        ['empty', []],
    ]);
    assert.equal(result.items[1].line, 4);
});

test('reports JSON errors and preserves the following details and items', () => {
    const result = parse('[ ] T title tag:json<<\n ["ok"]\n' +
        '>> options:json<< ["bad",] >> tag:after\n[ ] T next');
    assert.deepEqual(result.diagnostics, [
        { severity: 'error', code: 'invalid-json-detail', line: 3, column: 12 },
    ]);
    assert.deepEqual(result.items[0].details, [['tag', ['ok', 'after']], ['options', []]]);
    assert.equal(result.items[1].line, 4);

    const unclosed = parse('[ ] T title tag:json<<\n ["not closed >>"]\n[ ] T next');
    assert.equal(unclosed.diagnostics[0].code, 'invalid-json-detail');
    assert.equal(unclosed.items[1].line, 3);
});

test('flags JSON integers that would lose precision', () => {
    const result = parse('[ ] T title options:json<< {"large":9007199254740993} >> tag:after');
    assert.deepEqual(result.diagnostics, [
        { severity: 'unsupported', code: 'json-integer-precision', line: 1 },
        { severity: 'warning', code: 'custom-detail-key', line: 1, key: 'options' },
    ]);
    assert.equal(result.incomplete, true);
    assert.equal(result.hasErrors, false);
    assert.deepEqual(result.items[0].details, [['options', []], ['tag', ['after']]]);
});

test('uses the nearest less-indented item and keeps explicit parent values', () => {
    const result = parse([
        '[ ] T Root id:root id:second',
        '  [ ] T Child id:child',
        '    | Child body',
        '# separator',
        '',
        '    [ ] T Grandchild tag:before parent:json<< [] >> tag:after',
        '  [ ] T Sibling parent:second',
        '[ ] T Other id:other',
        '  [ ] T UnderOther',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, []);
    const parents = result.items.map(item => item.details.find(([key]) => key === 'parent')?.[1]);
    assert.deepEqual(parents, [undefined, ['root'], ['child'], ['second'], undefined, ['other']]);
    assert.deepEqual(result.items[2].details, [
        ['tag', ['before', 'after']], ['parent', ['child']],
    ]);
});

test('warns if no parent can be inferred without falling back to a distant ancestor', () => {
    const result = parse('  [ ] T Orphan\n[ ] T Root id:root\n' +
        '  [ ] T WithoutId\n    [ ] T Grandchild\n  [ ] T Sibling');
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'indent-no-parent', line: 1, column: 3 },
        { severity: 'warning', code: 'indent-parent-no-id', line: 4, column: 5 },
    ]);
    assert.equal(result.hasErrors, false);
    assert.deepEqual(result.items[3].details, []);
    assert.deepEqual(result.items[4].details, [['parent', ['root']]]);
});

test('checks calendar boundaries, clock values, fractions and offsets', () => {
    for (const detail of [
        'on:2000-02-29', 'on:0001-01-01', 'due:9999-12-31',
        'from:2024-02-29T23:59:59.000001+2359', 'at:08:30:05.1-03:30', 'at:08:30Z',
    ]) {
        assert.deepEqual(parse('[ ] T title ' + detail).diagnostics, [], detail);
    }
    for (const [key, value, code] of [
        ['on', '0000-01-01', 'invalid-date'],
        ['on', '1900-02-29', 'invalid-date'],
        ['on', '2024-13-01', 'invalid-date'],
        ['due', '2024-04-31', 'invalid-date-or-datetime'],
        ['at', '24:00', 'invalid-time-or-datetime'],
        ['at', '12:60', 'invalid-time-or-datetime'],
        ['at', '12:00:60', 'invalid-time-or-datetime'],
        ['at', '12:00:00.1234567', 'invalid-time-or-datetime'],
        ['at', '12:00+24:00', 'invalid-time-or-datetime'],
        ['at', '12:00+0060', 'invalid-time-or-datetime'],
        ['from', '2024-01-01', 'invalid-datetime'],
        ['to', '"2024-02-29 12:00"', 'invalid-datetime'],
        ['due', 'json<< "2024-02-29\\n" >>', 'invalid-date-or-datetime'],
    ]) {
        const detail = key + ':' + value;
        const result = parse('# comment\n[ ] T title ' + detail);
        assert.deepEqual(result.diagnostics, [
            { severity: 'warning', code, line: 2, key },
        ], detail);
        assert.equal(result.hasErrors, false, detail);
    }
});

test('reports one type error per affected temporal field and keeps the record', () => {
    const result = parse('[ ] T title due:invalid due:json<< [null, 1] >> at:json<< [] >>');
    assert.deepEqual(result.diagnostics, [
        { severity: 'error', code: 'detail-expects-text', line: 1, key: 'due' },
    ]);
    assert.equal(result.hasErrors, true);
    assert.equal(result.items.length, 1);
});

test('warns about reversed event ranges at fractional-second precision', () => {
    const result = parse([
        '[ ] E EarlierEnd from:2026-12-01T09:00:00.000002 to:2026-12-01T09:00:00.000001',
        '[ ] E Equal from:2026-12-01T09:00 to:2026-12-01T09:00:00.000000',
        '[ ] E FirstValues from:2026-12-01T09:00 to:2026-12-01T09:01 to:2026-12-01T08:00',
        '[ ] T Task from:2026-12-01T09:00 to:2026-12-01T08:00',
        '[ ] E Missing from:2026-12-01T09:00',
        '[ ] E Empty from:2026-12-01T09:00 to:json<< [] >>',
        '[ ] E Invalid from:2026-12-01T09:00 to:2026-12-01T24:00',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'event-end-before-start', line: 1, key: 'to' },
        { severity: 'warning', code: 'invalid-datetime', line: 7, key: 'to' },
    ]);
    assert.equal(result.hasErrors, false);
});

test('checks simple recurrence and identifies each problematic RRULE part', () => {
    const result = parse([
        '[ ] T Daily repeat:daily repeat:weekdays interval:2 count:3',
        '[ ] E Rules repeat:RRULE:FREQ=YEARLY;BYDAY=-1FR;BYMONTHDAY=-1;BYMONTH=2,12;UNTIL=20281231',
        '[ ] E Incorrect repeat:RRULE:FREQ=DAILY;COUNT=0;BYDAY=2MO;JUNK',
        '[ ] T Simple repeat:hourly interval:-1 count:0',
        '[ ] T Typed repeat:json<< [12,"daily"] >>',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'invalid-rrule', line: 3, key: 'repeat', part: 'COUNT' },
        { severity: 'warning', code: 'invalid-rrule', line: 3, key: 'repeat', part: 'BYDAY' },
        { severity: 'warning', code: 'invalid-repeat', line: 4, key: 'repeat' },
        { severity: 'warning', code: 'expected-positive-integer', line: 4, key: 'interval' },
        { severity: 'warning', code: 'expected-positive-integer', line: 4, key: 'count' },
        { severity: 'error', code: 'detail-expects-text', line: 5, key: 'repeat' },
    ]);
    assert.equal(result.hasErrors, true);
});

test('accepts all requirement states in short and JSON conditions', () => {
    const states = ['not_started', 'in_progress', 'done', 'canceled', 'moved', 'maybe', 'note',
        '[ ]', '[/]', '[x]', '[-]', '[>]', '[?]', '[N]'];
    const condition = JSON.stringify({ all: [
        { id: 'review', state: states },
        { any: ['materials=not_started,done', 'review=alias=done'] },
    ] });
    assert.deepEqual(parse('[ ] T Review id:review id:review=alias\n' +
        '[ ] T Materials id:materials\n[ ] T Submit requires:"review=' + states.join(',') + '" ' +
        'requires:json<< ' + condition + ' >>').diagnostics.map(d => d.code), ['invalid-id']);
});

test('reports the first problem in each requires value on its item line', () => {
    const result = parse('# comment\n[ ] T Submit requires:"a b=done" requires:review=done, ' +
        'requires:json<< [{"all":["ok=done",{"id":"other","state":[]}]}, ' +
        '{"all":[]}, {"id":"review","state":true}] >>\n[ ] T Next');
    assert.deepEqual(result.diagnostics, ['id', 'state', 'state', 'shape', 'state'].map(part =>
        ({ severity: 'error', code: 'invalid-requires', line: 2, key: 'requires', part })));
    assert.equal(result.hasErrors, true);
    assert.equal(result.items.length, 2);
});

test('checks ID syntax, preserves case, and keeps the first occurrence', () => {
    const result = parse([
        '[ ] T First id:Case id:case id:Case id:A.1@cal/team:class_1-test',
        '[ ] T Invalid id:"has space" id:"" id:""',
        '[ ] T Next id:Case id:case',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        ...Array.from({ length: 3 }, () =>
            ({ severity: 'warning', code: 'invalid-id', line: 2, key: 'id' })),
        { severity: 'warning', code: 'duplicate-id', line: 1, key: 'id', firstLine: 1, value: 'Case' },
        { severity: 'warning', code: 'duplicate-id', line: 3, key: 'id', firstLine: 1, value: 'Case' },
        { severity: 'warning', code: 'duplicate-id', line: 3, key: 'id', firstLine: 1, value: 'case' },
    ]);
    assert.equal(result.hasErrors, false);
});

test('reports a type error without indexing a non-text ID', () => {
    const result = parse('[ ] T Typed id:json<< [true,12,null] >>\n[ ] T Text id:True id:12');
    assert.deepEqual(result.diagnostics, [
        { severity: 'error', code: 'detail-expects-text', line: 1, key: 'id' },
    ]);
    assert.equal(result.hasErrors, true);
});

test('checks explicit and inferred references against the same input', () => {
    const result = parse([
        '[ ] T Parent id:parent',
        '  [ ] T Child id:child ref:child related:later',
        '[ ] T Later id:later id:alias',
        '[ ] T SameAlias id:alias',
        '[ ] T Other depends_on:alias requires:json<< {"all":["missing=done","missing=maybe"]} >>',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'duplicate-id', line: 4, key: 'id', firstLine: 3, value: 'alias' },
        { severity: 'warning', code: 'self-reference', line: 2, key: 'ref', value: 'child' },
        { severity: 'warning', code: 'ambiguous-reference', line: 5, key: 'depends_on', value: 'alias' },
        { severity: 'warning', code: 'missing-reference', line: 5, key: 'requires', value: 'missing' },
    ]);
    assert.equal(result.hasErrors, false);
});

test('finds separate cycles and ignores a dependency edge duplicated by blocks', () => {
    const result = parse([
        '[ ] T A id:a depends_on:b',
        '[ ] T B id:b depends_on:a blocks:a',
        '[ ] T C id:c parent:d',
        '[ ] T D id:d parent:c',
        '[ ] T E id:e ref:f',
        '[ ] T F id:f ref:e',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'reference-cycle', line: 3, key: 'parent', path: ['c', 'd', 'c'] },
        { severity: 'warning', code: 'reference-cycle', line: 1, key: 'depends_on', path: ['a', 'b', 'a'] },
    ]);
});

test('walks a deep parent cycle iteratively and reports its starting line', () => {
    const ids = Array.from({ length: 500 }, (_, i) => 'a' + i);
    const text = ids.map((id, i) =>
        '[ ] T T id:' + id + ' parent:' + ids[(i + 1) % ids.length]).join('\n');
    assert.deepEqual(parse(text).diagnostics, [
        { severity: 'warning', code: 'reference-cycle', line: 1, key: 'parent', path: [...ids, ids[0]] },
    ]);
});

test('checks authored calendar order for follows and replaced_by', () => {
    const result = parse([
        '[ ] T Old id:old on:2026-10-10',
        '[ ] T Replacement id:replacement on:2026-10-07',
        '[ ] T Source id:source due:2026-10-08T23:30-11:00 do:2026-10-15 follows:old replaced_by:replacement',
        '[ ] T Same id:same from:2026-10-10T01:00+14:00 follows:old',
        '[ ] T NoDate id:undated follows:old',
        '[ ] T NoId on:2026-10-07 follows:old',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'custom-detail-key', line: 3, key: 'follows' },
        { severity: 'warning', code: 'custom-detail-key', line: 3, key: 'replaced_by' },
        { severity: 'warning', code: 'custom-detail-key', line: 4, key: 'follows' },
        { severity: 'warning', code: 'custom-detail-key', line: 5, key: 'follows' },
        { severity: 'warning', code: 'custom-detail-key', line: 6, key: 'follows' },
        { severity: 'warning', code: 'temporal-reference-order', line: 3, key: 'replaced_by', value: 'replacement' },
        { severity: 'warning', code: 'temporal-reference-order', line: 3, key: 'follows', value: 'old' },
    ]);
});

test('does not compare ambiguous or self temporal references', () => {
    const result = parse([
        '[ ] T Old id:old id:alias on:2026-10-10 follows:alias',
        '[ ] T Copy id:old on:2026-10-10',
        '[ ] T New id:new on:2026-10-07 follows:old',
        '[ ] T AmbiguousSource id:old id:unique on:2026-10-07 follows:later',
        '[ ] T Later id:later on:2026-10-12',
    ].join('\n'));
    assert.equal(result.diagnostics.some(d => d.code === 'temporal-reference-order'), false);
});

test('warns when completed items depend on open items or closed parents have open children', () => {
    const result = parse([
        '[x] T Parent id:p done:2026-10-01 depends_on:child',
        '  [/] T Child id:child',
        '[?] T Other parent:p',
        '[-] T Canceled id:c depends_on:child',
        '[>] T Moved parent:c',
        '[N] N Note parent:c',
        '[x] T Okay done:2026-10-01 depends_on:c',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'completed-with-open-dependency', line: 1, key: 'depends_on', value: 'child' },
        { severity: 'warning', code: 'closed-parent-with-open-children', line: 1, key: 'id', value: 'p', childCount: 2 },
        { severity: 'warning', code: 'closed-parent-with-open-children', line: 4, key: 'id', value: 'c', childCount: 1 },
    ]);
});

test('checks status fields and recommends markers for open and closed intervals', () => {
    const result = parse([
        '[/] S Active from:2026-10-01T09:00 state:focus',
        '[x] S Closed from:2026-10-01T09:00 to:2026-10-01T10:00 state:custom',
        '[ ] S Missing',
        '[/] S BadEnd from:2026-10-01T09:00 to:invalid state:unknown',
    ].join('\n'));
    assert.deepEqual(result.diagnostics.map(({ severity, code, line }) => [severity, code, line]), [
        ['error', 'status-missing-from', 3],
        ['error', 'status-missing-state', 3],
        ['warning', 'status-open-marker', 3],
        ['warning', 'invalid-datetime', 4],
        ['warning', 'unknown-state', 4],
        ['error', 'status-invalid-to', 4],
        ['warning', 'status-closed-marker', 4],
    ]);
    assert.equal(result.hasErrors, true);
});

test('checks message participants and notification interval boundaries', () => {
    const result = parse([
        '[ ] M Missing notify_from:2026-10-01',
        '[ ] M Ordered sender:self recipient:a recipient:b notify_from:2026-10-01 notify_to:2026-10-01',
        '[ ] M Reversed sender:self recipient:a notify_from:2026-10-02T00:00 notify_to:2026-10-01',
        '[ ] M Empty sender:self recipient:a notify_from:json<< [] >> notify_to:2026-10-01',
        '[ ] T Task notify_from:2026-10-02 notify_to:2026-10-01',
    ].join('\n'));
    assert.deepEqual(result.diagnostics.map(({ code, line, key }) => [code, line, key]), [
        ['message-missing-sender', 1, 'sender'],
        ['message-missing-recipient', 1, 'recipient'],
        ['notification-missing-boundary', 1, 'notify_to'],
        ['notification-end-before-start', 3, 'notify_to'],
    ]);
});

test('validates progress without losing precision in large fractions', () => {
    const result = parse('[ ] T Work progress:9007199254740993/9007199254740992 ' +
        'progress:3/5 progress:100% progress:0/0');
    assert.deepEqual(result.diagnostics.map(d => d.code), ['invalid-progress', 'invalid-progress']);
});

test('validates normalized event timestamps and handles sparse large sequences', () => {
    const sequence = '100000000000000000000';
    const result = parse([
        '[ ] T Work id:work progress:50%',
        '[N] N Event record:progress_event id:PE-work-' + sequence + ' parent:work ' +
            'at:2026-11-27T10:00:00.25+0900 sequence:' + sequence +
            ' transaction:tx source_revision:' + 'a'.repeat(64) +
            ' operation:set before_progress:0% after_progress:50%',
    ].join('\n'));
    assert.deepEqual(result.diagnostics.map(d => [d.code, d.line]), [
        ['progress-event-timestamp', 2], ['progress-history-gap', 2],
    ]);
});

test('accepts continuous history and reports duplicated events', () => {
    const item = '[ ] T Work id:work progress:50%';
    const event = '[N] N Event record:progress_event id:PE-work-000001 parent:work ' +
        'at:2026-11-27T10:00:00Z sequence:1 transaction:tx source_revision:' + 'a'.repeat(64) +
        ' operation:set before_missing:true after_progress:50%';
    assert.deepEqual(parse([item, event].join('\n')).diagnostics, []);
    const duplicates = parse([item, event, event].join('\n')).diagnostics;
    assert.deepEqual(duplicates.map(d => [d.code, d.key]), [
        ['duplicate-id', 'id'],
        ['progress-event-duplicate', 'id'],
        ['progress-event-duplicate', 'transaction'],
        ['progress-event-duplicate', 'sequence'],
    ]);
});

test('accepts partial item histories and detects duplicate events', () => {
    const sequence = '100000000000000000000';
    const item = '[ ] T Item id:item';
    const event = '[N] N Event record:item_event id:IE-item-' + sequence +
        ' parent:item event:status_changed at:2026-11-27T09:00:00Z sequence:' + sequence +
        ' transaction:tx source_revision:' + 'a'.repeat(64) +
        ' before_status:"[/]" after_status:"[ ]"';
    assert.deepEqual(parse([item, event].join('\n')).diagnostics, []);
    const result = parse([item, event, event].join('\n'));
    assert.deepEqual(result.diagnostics.map(d => [d.code, d.key]), [
        ['duplicate-id', 'id'],
        ['item-event-duplicate', 'id'],
        ['item-event-duplicate', 'transaction'],
        ['item-event-duplicate', 'sequence'],
        ['item-history-discontinuous', 'before_status'],
    ]);
});

test('warns about mismatched item markers and done fields', () => {
    const result = parse([
        '[N] T Task',
        '[ ] N Note',
        '[x] J Journal',
        '[/] T Task done:2026-11-27',
        '[x] S Closed from:2026-11-27T09:00 to:2026-11-27T10:00 state:focus',
        '[x] T Done done:2026-11-27',
        '[x] T Empty done:json<< [] >>',
        '[N] J Journal',
    ].join('\n'));
    assert.deepEqual(result.diagnostics.map(({ code, line }) => [code, line]), [
        ['note-marker-with-actionable-type', 1],
        ['note-item-with-workflow-marker', 2],
        ['note-item-with-workflow-marker', 3],
        ['completed-item-missing-done', 3],
        ['done-without-completed-marker', 4],
    ]);
    assert.equal(result.hasErrors, false);
});

test('suggests exact compact durations and validates one importance value', () => {
    const result = parse([
        '[ ] T Clean est:0m elapsed:1h05m importance:normal',
        '[ ] T Work est:9007199254740993h60m importance:HIGH',
        '[ ] T Invalid elapsed:1h5 importance:json<< [true] >>',
    ].join('\n'));
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'noncompact-duration', line: 2, key: 'est', part: '9007199254740994h' },
        { severity: 'warning', code: 'invalid-importance', line: 2, key: 'importance' },
        { severity: 'warning', code: 'invalid-duration', line: 3, key: 'elapsed' },
        { severity: 'error', code: 'detail-expects-text', line: 3, key: 'importance' },
    ]);
});

test('excludes unknown format versions', () => {
    const future = parse('#! format_version: 2\nanything');
    assert.equal(future.incomplete, true);
    assert.equal(future.items.length, 0);
    assert.equal(future.diagnostics[0].code, 'unsupported-format');
});

test('enforces UTF-8 size and tracks errors beyond the display cap', () => {
    assert.equal(parse('#' + 'あ'.repeat(5461)).hasErrors, false);
    assert.equal(parse('#' + 'あ'.repeat(5461) + 'x').diagnostics[0].code, 'input-too-large');
    const result = parse(('[ ] T "\\q"\n').repeat(101) + 'bad');
    assert.equal(result.diagnostics.length, 100);
    assert.equal(result.diagnosticCount, 102);
    assert.equal(result.hasErrors, true);
});

test('keeps independent document boundaries while resolving shared references', () => {
    const result = parseDocuments([
        { source: 'first', text: '[ ] T Root id:root\n  [ ] T Child id:child' },
        { source: 'second', text: '| orphan\n  [ ] T Next ref:child' },
        { source: 'third', text: '#! format_version: 2\n[ ] T Ignored' },
    ]);
    assert.deepEqual(result.items.map(({ source, line }) => [source, line]), [
        ['first', 1], ['first', 2], ['second', 2],
    ]);
    assert.deepEqual(result.diagnostics, [
        {
            severity: 'error', code: 'orphan-body', source: 'second', line: 1, column: 1,
            span: { start: { line: 1, column: 1 }, end: { line: 1, column: 9 } },
        },
        { severity: 'warning', code: 'indent-no-parent', source: 'second', line: 2, column: 3 },
        { severity: 'unsupported', code: 'unsupported-format', source: 'third', line: 1 },
    ]);
    assert.equal(result.hasErrors, true);
    assert.equal(result.incomplete, true);
});

test('shares the diagnostic cap and tracks errors from later documents', () => {
    const result = parseDocuments([
        { source: 'warnings', text: '[ ] T Example custom:x\n'.repeat(100) },
        { source: 'error', text: '| orphan' },
    ]);
    assert.equal(result.diagnostics.length, 100);
    assert.equal(result.diagnosticCount, 101);
    assert.equal(result.hasErrors, true);
});

test('uses a configured ID for hierarchy, reference cycles, and history parents', () => {
    const result = parse([
        '[ ] T A uid:a id:ordinary depends_on:b',
        '  [ ] T B uid:b depends_on:a',
        '[N] N Event record:item_event id:IE-a-000001 parent:a event:created ' +
            'at:2026-11-01T09:00:00Z sequence:1 transaction:tx ' +
            'source_revision:' + 'a'.repeat(64) + ' item_kind:T item_title:A after_status:"[ ]"',
    ].join('\n'), { idKey: 'uid' });
    assert.deepEqual(result.items[1].details.at(-1), ['parent', ['a']]);
    assert.deepEqual(result.diagnostics, [
        { severity: 'warning', code: 'reference-cycle', line: 1, key: 'depends_on', path: ['a', 'b', 'a'] },
    ]);
});

test('validates generic custom fields and suppresses W106 only where declared', () => {
    const config = {
        custom_fields: {
            energy: { type: 'enum', values: ['low', 'medium', 'high'], kinds: ['N'] },
            score: { type: 'integer', minimum: 1, maximum: 5, required: true, kinds: ['N'] },
            label: { type: 'string', min_length: 2, max_length: 4, pattern: '^[a-z]+$', kinds: ['N'] },
        },
    };
    const result = parse([
        '[N] N Note energy:high score:3 label:ok',
        '[N] N Invalid energy:extreme score:9 label:A',
        '[ ] T Task energy:high',
        '[N] N Missing energy:low label:longer',
    ].join('\n'), { customFields: config.custom_fields });
    assert.deepEqual(result.diagnostics.map(({ code, line, key, message }) => [code, line, key, message]), [
        ['custom-detail-key', 3, 'energy', undefined],
        ['CF006', 2, undefined, "Custom field 'energy' value 'extreme' must be one of: low, medium, high."],
        ['CF006', 2, undefined, "Custom field 'score' value '9' must be at most 5."],
        ['CF006', 2, undefined, "Custom field 'label' value 'A' must contain at least 2 characters."],
        ['CF008', 4, undefined, "Item is missing required custom field 'score'."],
        ['CF006', 4, undefined, "Custom field 'label' value 'longer' must contain at most 4 characters."],
    ]);
    assert.equal(result.hasErrors, true);
});

test('reports custom-field registry errors and excludes ticket records', () => {
    const invalid = parse('[ ] T Item', { customFields: {
        due: { type: 'string' }, bad: { type: 'unknown', privacy: 'secret' },
    } });
    assert.deepEqual(invalid.diagnostics.map(({ code, line, message }) => [code, line, message]), [
        ['CF003', undefined, "Custom field 'due' conflicts with a known life.txt detail key."],
        ['CF001', undefined, "Custom field 'bad' has unknown metadata keys: privacy."],
        ['CF004', undefined, "Custom field 'bad' has unsupported type 'unknown'; use one of: string, integer, number, boolean, date, datetime, duration, enum."],
    ]);

    const tickets = parse('[N] N Ticket record:ticket energy:unknown\n[N] N Note energy:unknown', {
        customFields: { energy: { type: 'enum', values: ['ok'], kinds: ['N'] } },
    });
    assert.deepEqual(tickets.diagnostics.map(({ code, line }) => [code, line]), [
        ['custom-detail-key', 1],
        ['CF006', 2],
    ]);
});

test('keeps custom_fields in checker settings alongside ID and attachment options', () => {
    const options = parseCheckerConfig(JSON.stringify({
        ids: { key: 'uid' },
        attachments: { max_files: 9 },
        custom_fields: { mood: { type: 'enum', values: ['calm'] } },
    }));
    assert.equal(options.idKey, 'uid');
    assert.deepEqual(options.attachments, { max_files: 9 });
    assert.deepEqual(options.customFields, { mood: { type: 'enum', values: ['calm'] } });
});
