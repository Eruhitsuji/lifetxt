import { constants } from 'node:fs';
import { open } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { checkAttachments } from './attachments.mjs';
import { diagnosticContract, parse, parseCheckerConfig, parseDocuments } from './parser.mjs';

function escapeConsole(text) {
    return text.replace(/[^\x20-\x7e]/g, char =>
        '\\u' + char.charCodeAt(0).toString(16).padStart(4, '0'));
}

function quoteId(value) {
    return escapeConsole(JSON.stringify(value));
}
const usage = 'Usage: node check.mjs [--config PATH] [--check-files | --verify-files] FILE [FILE ...]';
const categories = new Set([
    'syntax', 'schema', 'style', 'time', 'status', 'message', 'id', 'reference',
    'recurrence', 'duration', 'workflow', 'files', 'semantic',
]);
const parserMessages = new Map([
    ['E010', 'Expected detail in key:value form.'],
    ['E018', 'Unclosed quoted value.'],
    ['E017', 'Backslash at end of quoted value is not a valid escape.'],
    ['E019', 'Move the continuation below an item line, or convert it to a normal item.'],
    ['E020', 'Add the continued line after the trailing backslash, or remove the backslash.'],
    ['E021', 'Continue into a normal item line instead of a body continuation line.'],
    ['E022', 'Use repeated one-line body: details, or keep a single multiline continuation block.'],
    ['E023', 'Write one valid JSON value between json<< and >>, with whitespace on both sides.'],
    ['W005', 'Only \\\" and \\\\ escapes are defined by the specification.'],
    ['W220', 'Move the item to column 1 or add an explicit parent: detail.'],
    ['W221', 'Add an id: detail to the parent item, or add parent: explicitly here.'],
]);
const parserHints = new Map([
    ['E010', 'Write details as key:value with no space around the colon.'],
    ['E018', 'Add the closing double quote for this value.'],
    ['E017', 'Escape only double quotes or backslashes, or remove the trailing backslash.'],
    ['E019', 'Move the continuation below an item line, or convert it to a normal item.'],
    ['E020', 'Add the continued line after the trailing backslash, or remove the backslash.'],
    ['E021', 'Continue into a normal item line instead of a body continuation line.'],
    ['E022', 'Use repeated one-line body: details, or keep a single multiline continuation block.'],
    ['E023', 'Write one valid JSON value between json<< and >>, with whitespace on both sides.'],
    ['W005', 'Use only double-quote and backslash escapes inside quoted strings.'],
    ['W220', 'Move the item to column 1 or add an explicit parent: detail.'],
    ['W221', 'Add an id: detail to the parent item, or add parent: explicitly here.'],
    ['W201', 'Rewrite the value as YYYY-MM-DD.'],
    ['W202', 'Rewrite from: or to: as YYYY-MM-DDTHH:MM, optionally adding seconds, fractional seconds, or timezone.'],
    ['W203', 'Rewrite the value as YYYY-MM-DD or YYYY-MM-DDTHH:MM.'],
    ['W204', 'Rewrite the value as HH:MM, HH:MM:SS, or a full datetime.'],
    ['W105', 'Rename the key to lowercase_snake_case if it is intended to be portable.'],
    ['W106', 'Keep the custom key if intentional, or rename it to a documented key for this item type.'],
]);

async function readInput(path) {
    if (path === '-') {
        const chunks = [];
        for await (const chunk of process.stdin) chunks.push(Buffer.from(chunk));
        return new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks));
    }
    const file = await open(path, constants.O_RDONLY | (constants.O_NONBLOCK ?? 0));
    try {
        if (!(await file.stat()).isFile()) throw new Error('Expected a regular file');
        const chunks = [];
        const buffer = Buffer.alloc(64 * 1024);
        while (true) {
            const { bytesRead } = await file.read(buffer, 0, buffer.length);
            if (bytesRead === 0) break;
            chunks.push(Buffer.from(buffer.subarray(0, bytesRead)));
        }
        return new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks));
    } finally {
        await file.close();
    }
}

async function readConfig(path) {
    try {
        return parseCheckerConfig(await readInput(path));
    } catch (error) {
        throw new Error(`Config ${quoteId(path)}: ${escapeConsole(error.message)}`);
    }
}

const args = process.argv.slice(2);
try {
    const options = parseArguments(args);
    if (options.help) {
        console.log(`${usage}\nChecks supported life.txt syntax and values.\n\n` +
            'Options: --config PATH --format text|json|sarif --ignore CODE ' +
            '--severity error|warning --code CODE --category CATEGORY ' +
            '--warnings-as-errors --check-files --verify-files --no-files');
    } else {
        if (!options.paths.length) options.paths.push('-');
        await checkFiles(options.paths, options.configPath, options);
    }
} catch (error) {
    console.error(error.message);
    process.exitCode = error.exitCode ?? 2;
}

function parseArguments(values) {
    const options = {
        paths: [], format: 'text', checkFilesOption: false, verifyFiles: false,
        noFiles: false, warningsAsErrors: false, severities: [], codes: [], categories: [], ignores: [],
    };
    let positionalOnly = false;
    function valueFor(option, index) {
        const value = values[index + 1];
        if (value === undefined || value.startsWith('--')) throw new Error(`Option ${option} requires a value.`);
        return value;
    }
    for (let index = 0; index < values.length; index++) {
        const raw = values[index];
        if (positionalOnly) { options.paths.push(raw); continue; }
        if (raw === '--') { positionalOnly = true; continue; }
        const equals = raw.indexOf('=');
        const option = equals < 0 ? raw : raw.slice(0, equals);
        const inlineValue = equals < 0 ? undefined : raw.slice(equals + 1);
        const take = () => {
            const value = inlineValue ?? valueFor(option, index);
            if (inlineValue === undefined) index++;
            if (!value) throw new Error(`Option ${option} requires a value.`);
            return value;
        };
        if (option === '--help' && inlineValue === undefined) { options.help = true; continue; }
        if (option === '--config') { options.configPath = take(); continue; }
        if (option === '--format') {
            options.format = take();
            if (!['text', 'json', 'sarif'].includes(options.format)) throw new Error(`Invalid format: ${options.format}.`);
            continue;
        }
        if (option === '--severity') { options.severities.push(...splitValues(take()).map(value => value.toLowerCase())); continue; }
        if (option === '--code') { options.codes.push(...splitValues(take()).map(value => value.toUpperCase())); continue; }
        if (option === '--category') { options.categories.push(...splitValues(take()).map(value => value.toLowerCase())); continue; }
        if (option === '--ignore') { options.ignores.push(...splitValues(take()).map(value => value.toUpperCase())); continue; }
        if (inlineValue !== undefined) throw new Error(`Unknown option: ${raw}.`);
        if (option === '--warnings-as-errors') { options.warningsAsErrors = true; continue; }
        if (option === '--check-files') { options.checkFilesOption = true; continue; }
        if (option === '--verify-files') { options.checkFilesOption = true; options.verifyFiles = true; continue; }
        if (option === '--no-files') { options.noFiles = true; continue; }
        if (raw.startsWith('-') && raw !== '-') throw new Error(`Unknown option: ${raw}.`);
        options.paths.push(raw);
    }
    const invalidSeverities = [...new Set(options.severities.filter(value => !['error', 'warning'].includes(value)))].sort();
    if (invalidSeverities.length) {
        const error = new Error(`Unknown diagnostic severity: ${invalidSeverities.join(', ')}.`);
        error.exitCode = 1;
        throw error;
    }
    const invalidCategories = [...new Set(options.categories.filter(value => !categories.has(value)))].sort();
    if (invalidCategories.length) {
        const error = new Error(`Unknown diagnostic category: ${invalidCategories.join(', ')}.`);
        error.exitCode = 1;
        throw error;
    }
    return options;
}

function splitValues(value) {
    return value.split(',').map(part => part.trim()).filter(Boolean);
}

function messageFor(diagnostic, coreCode) {
    const { key, value, firstLine, firstSource, source, part, childCount, itemType, attachmentPath, resolved, idKey, matchCount, role } = diagnostic;
    if (diagnostic.message) return diagnostic.message;
    if (coreCode === 'E017') return `Backslash at end of quoted ${role ?? 'value'} is not a valid escape.`;
    if (coreCode === 'E018') return `Unclosed quoted ${role ?? 'value'}.`;
    if (coreCode === 'W106') return `Detail key '${key}' is custom for type ${itemType}; it will be preserved.`;
    if (coreCode === 'W105') return `Detail key ${key} should use lowercase ASCII letters, digits, and underscores.`;
    if (coreCode === 'W213') {
        const firstAt = firstSource ?? source ? `${firstSource ?? source}:${firstLine}` : `line ${firstLine}`;
        return `Duplicate ${key ?? 'id'}:${value}; first seen at ${firstAt}.`;
    }
    if (coreCode === 'W215') return `Reference ${key ?? 'ref'}:${value} does not match any ${idKey ?? 'id'}: value.`;
    if (coreCode === 'W216') return `Self reference ${key ?? 'ref'}:${value}.`;
    if (coreCode === 'W218') return `Reference ${key ?? 'ref'}:${value} is ambiguous because ${idKey ?? 'id'}:${value} appears ${matchCount} times.`;
    if (coreCode === 'W225') {
        const ids = diagnostic.childIds?.length ? diagnostic.childIds.join(', ') : '(no id)';
        return `Completed/canceled parent ${idKey ?? 'id'}:${value} has ${childCount} open child(ren): ${ids}.`;
    }
    if (coreCode === 'W223') return `Invalid recurrence rule${part ? ` part ${part}` : ''}.`;
    if (coreCode === 'W201') return `${key}: should use YYYY-MM-DD.`;
    if (coreCode === 'W202') return `${key}: should use YYYY-MM-DDTHH:MM, optionally with :SS, fractional seconds, and timezone.`;
    if (coreCode === 'W203') return `${key}: should use YYYY-MM-DD or YYYY-MM-DDTHH:MM, optionally with :SS, fractional seconds, and timezone.`;
    if (coreCode === 'W204') return `${key}: should use HH:MM or YYYY-MM-DDTHH:MM.`;
    if (coreCode === 'W206') return 'to: must not be earlier than from:.';
    if (coreCode === 'W217') return `Parent reference cycle detected: ${diagnostic.path?.join(' -> ')}.`;
    if (coreCode === 'W227') return `Dependency cycle detected (depends_on/blocks): ${diagnostic.path?.join(' -> ')}.`;
    if (['W228', 'W229', 'W230', 'W231'].includes(coreCode)) {
        const relation = { W228: 'duplicate_of', W229: 'replaced_by', W230: 'follows', W231: 'realizes' }[coreCode];
        return `${relation} reference cycle detected: ${diagnostic.path?.join(' -> ')}.`;
    }
    if (coreCode === 'W220') return 'Indented item has no less-indented parent item; add parent: explicitly or move it to column 1.';
    if (coreCode === 'W221') return 'The nearest less-indented item has no ID; add id: to the parent or parent: here.';
    if (coreCode === 'W401') return `${key}:${attachmentPath ?? value} does not exist (looked in ${resolved}).`;
    if (coreCode === 'W402') {
        const recorded = String(value ?? '').match(/#sha256=([0-9a-f]+)/i)?.[1] ?? '';
        const actual = String(part ?? '').replace(/^SHA-256\s+/, '');
        return `${key}:${attachmentPath ?? value} changed since its hash was recorded (${recorded} -> ${actual}). Run \`lifetxt files --update\`.`;
    }
    if (coreCode === 'W403') return `${key}:${attachmentPath ?? value} has the wrong kind of target.`;
    if (coreCode === 'W404' || coreCode === 'W405') return `${key}:${attachmentPath ?? value} ${part}.`;
    if (coreCode === 'W407') return `${key}:${attachmentPath ?? value} could not be read. ${part ?? ''}`.trim();
    return parserMessages.get(coreCode) ?? `${coreCode} diagnostic.`;
}

function outputDiagnostic(diagnostic) {
    const contract = diagnosticContract(diagnostic);
    const output = {
        severity: diagnostic.severity,
        code: contract.code,
        category: contract.category,
        message: messageFor(diagnostic, contract.code),
    };
    for (const key of ['source', 'line', 'column', 'span']) {
        if (diagnostic[key] !== undefined) output[key] = diagnostic[key];
    }
    output.hint = diagnostic.hint ?? parserHints.get(contract.code) ?? '';
    return output;
}

function renderSarif(diagnostics) {
    const rows = diagnostics.map(outputDiagnostic);
    const rules = new Map();
    for (const diagnostic of rows) {
        if (!rules.has(diagnostic.code)) {
            rules.set(diagnostic.code, {
                id: diagnostic.code, name: diagnostic.code,
                properties: { category: diagnostic.category },
                ...(diagnostic.code === 'W213' ? {
                    shortDescription: { text: 'Two items share the same id: value within the same id namespace.' },
                } : {}),
                ...(diagnostic.code === 'W106' ? {
                    shortDescription: { text: "This detail key is not a known or recommended key for the item's type; it is kept as custom data." },
                } : {}),
            });
        }
    }
    const results = rows.map(diagnostic => {
        const region = {};
        if (diagnostic.line !== undefined) region.startLine = diagnostic.line;
        if (diagnostic.column !== undefined) region.startColumn = diagnostic.column;
        if (diagnostic.span?.end?.line !== undefined) region.endLine = diagnostic.span.end.line;
        if (diagnostic.span?.end?.column !== undefined) region.endColumn = diagnostic.span.end.column;
        const physicalLocation = {};
        if (diagnostic.source !== undefined) physicalLocation.artifactLocation = {
            uri: pathToFileURL(diagnostic.source).href,
        };
        if (Object.keys(region).length) physicalLocation.region = region;
        const result = {
            ruleId: diagnostic.code,
            level: diagnostic.severity === 'error' ? 'error' : 'warning',
            message: { text: diagnostic.message },
        };
        if (Object.keys(physicalLocation).length) result.locations = [{ physicalLocation }];
        if (diagnostic.hint) result.properties = { hint: diagnostic.hint };
        return result;
    });
    return JSON.stringify({
        '$schema': 'https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json',
        version: '2.1.0',
        runs: [{ tool: { driver: { name: 'lifetxt', version: '1.0.5.6', informationUri: 'https://github.com/Eruhitsuji/lifetxt', rules: [...rules.values()] } }, results }],
    }, null, 2) + '\n';
}

function exitCode(diagnostics, warningsAsErrors, incomplete) {
    if (diagnostics.some(diagnostic => diagnostic.severity === 'error')) return 1;
    if (warningsAsErrors && diagnostics.some(diagnostic => diagnostic.severity === 'warning')) return 1;
    return incomplete ? 3 : 0;
}

function renderTextDiagnostic(diagnostic, documents) {
    const value = outputDiagnostic(diagnostic);
    const location = diagnostic.source === undefined
        ? `${diagnostic.line ?? ''}${diagnostic.column === undefined ? '' : `:${diagnostic.column}`}`
        : `${diagnostic.source}:${diagnostic.line ?? ''}${diagnostic.column === undefined ? '' : `:${diagnostic.column}`}`;
    let output = `${location}  ${diagnostic.severity.toUpperCase()} ${value.code}  ${value.message}\n`;
    const document = documents.find(row => row.source === diagnostic.source);
    const sourceLine = document?.text.split(/\r\n|\n|\r|\u2028|\u2029/)[(diagnostic.line ?? 1) - 1];
    if (sourceLine !== undefined) output += `\n${diagnostic.line} | ${sourceLine}\n`;
    if (value.hint) output += `\nHint: ${value.hint}\n`;
    if (value.code === 'W225') {
        output += '\n  Hint: To resolve W225, either (1) close children manually, ' +
            '(2) run archive --orphan-children adopt, or (3) run archive --orphan-children promote.\n';
    }
    return output + '\n';
}

async function checkFiles(paths, configPath, cliOptions) {
    try {
        const options = configPath === undefined ? {} : await readConfig(configPath);
        const parserOptions = { ...options, maxBytes: Infinity, maxDiagnostics: Infinity };
        const documents = [];
        for (const source of paths) {
            try {
                documents.push({ ...(source === '-' ? {} : { source }), text: await readInput(source) });
            } catch (error) {
                if (paths.length === 1) throw error;
                throw new Error(`${quoteId(source)}: ${escapeConsole(error.message)}`);
            }
        }
        const result = documents.length === 1 && documents[0].source === undefined
            ? parse(documents[0].text, parserOptions)
            : parseDocuments(documents, parserOptions);
        if (cliOptions.checkFilesOption && !cliOptions.noFiles) {
            await checkAttachments(result, paths[0], cliOptions.verifyFiles, options.attachments);
        }
        const filtered = result.diagnostics.filter(diagnostic => {
            const contract = diagnosticContract(diagnostic);
            if (cliOptions.ignores.includes(contract.code.toUpperCase())) return false;
            if (cliOptions.severities.length && !cliOptions.severities.includes(diagnostic.severity.toLowerCase())) return false;
            if (cliOptions.codes.length && !cliOptions.codes.includes(contract.code.toUpperCase())) return false;
            if (cliOptions.categories.length && !cliOptions.categories.includes(contract.category.toLowerCase())) return false;
            return true;
        });
        if (cliOptions.format === 'json') {
            console.log(JSON.stringify(filtered.map(outputDiagnostic), null, 2));
            process.exitCode = exitCode(filtered, cliOptions.warningsAsErrors, result.incomplete);
            return;
        }
        if (cliOptions.format === 'sarif') {
            process.stdout.write(renderSarif(filtered));
            process.exitCode = exitCode(filtered, cliOptions.warningsAsErrors, result.incomplete);
            return;
        }
        for (const diagnostic of filtered) process.stdout.write(renderTextDiagnostic(diagnostic, documents));
        if (result.diagnosticCount > result.diagnostics.length) {
            console.log(`${result.diagnosticCount - result.diagnostics.length} additional diagnostics omitted.`);
        }
        if (result.incomplete) console.log('Some input was not checked. Use lifetxt check for full validation.');
        if (!filtered.length && (cliOptions.severities.length || cliOptions.codes.length || cliOptions.categories.length || cliOptions.ignores.length)) {
            console.log(`OK: ${result.items.length} item(s), 0 matching diagnostic(s)`);
        } else if (!filtered.length && !result.incomplete) {
            console.log(`OK: ${result.items.length} item(s)`);
        } else {
            const errors = filtered.filter(diagnostic => diagnostic.severity === 'error').length;
            const warnings = filtered.filter(diagnostic => diagnostic.severity === 'warning').length;
            console.log(`${filtered.length} problem(s): ${errors} errors, ${warnings} warnings`);
        }
        process.exitCode = exitCode(filtered, cliOptions.warningsAsErrors, result.incomplete);
    } catch (error) {
        console.error(error.message);
        process.exitCode = 1;
    }
}
