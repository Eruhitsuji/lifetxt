import {
    DIRECTORY_IGNORES, MAX_BYTES, MAX_DIAGNOSTICS, MAX_DIRECTORY_BYTES, MAX_DIRECTORY_FILES, MAX_FILES,
    diagnosticContract, parse, parseCheckerConfig, parseDocuments, splitAttachmentValue,
} from './parser.mjs';

const messages = {
    ja: {
        'attachment-hash-changed': value => `${JSON.stringify(value)} のSHA-256が記録と一致しません。`,
        'attachment-hash-too-large': value => `${JSON.stringify(value)} は照合するファイルに16 MiBを超えるものがあるため確認できません。`,
        'attachment-hash-unavailable': value => `${JSON.stringify(value)} のSHA-256照合にはWeb Cryptoが利用できるブラウザー環境が必要です。`,
        'attachment-unreadable': value => `${JSON.stringify(value)} の内容を読み込めませんでした。`,
        'attachment-directory-limit': value => `${JSON.stringify(value)} はディレクトリの照合上限（2,000ファイル・200 MiB）を超えています。`,
        'attachment-invalid-value': value => `${JSON.stringify(value)} のパスまたはハッシュの形式が無効です。`,
        'attachment-folder-unavailable': value => `${JSON.stringify(value)} を確認するには添付フォルダーを選択してください。`,
        'attachment-outside-folder': value => `${JSON.stringify(value)} は選択フォルダー内の相対パスとして確認できません。`,
        'attachment-missing': value => `${JSON.stringify(value)} は選択フォルダーに見つかりません。`,
        'attachment-wrong-type': value => `${JSON.stringify(value)} は指定された種別と異なります。`,
        'attachment-directory-unobserved': value => `${JSON.stringify(value)} に属するファイルが見つかりません。空のフォルダーは確認できません。`,
        readingFiles: 'ファイルを読み込み中です。',
        invalidConfig: name => `${name} の設定が無効です。JSONオブジェクトとIDキーを確認してください。`,
        tooManyFiles: limit => `選択できるのは最大${limit}ファイルです。`,
        fileTooLarge: name => `${name} は16 KiBを超えています。`,
        fileReadError: name => `${name} をUTF-8ファイルとして読み込めませんでした。`,
        fileLine: (name, line) => `${name} の${line}行目`,
        'item-event-missing': '項目イベントに必須フィールドがありません。',
        'item-event-cardinality': '必須フィールドを1回だけ指定してください。',
        'item-event-type': '未対応のイベント種別です。',
        'item-event-payload': '種別ごとの必須フィールドを1回だけ指定してください。',
        'item-event-unknown-field': 'このイベント種別で使えないフィールドがあります。',
        'item-event-repeated': 'フィールドを繰り返し指定できません。',
        'item-event-timestamp': '日時を秒単位のUTC（Z）で指定してください。',
        'item-event-sequence': '連番には正の整数を指定してください。',
        'item-event-revision': '元のリビジョンを小文字のSHA-256で指定してください。',
        'item-event-field': 'このイベント種別で使えないフィールド値です。',
        'item-event-schedule-value': '変更前後それぞれに、値または欠損フラグのいずれかを指定してください。',
        'item-event-unchanged-status': '変更前と変更後の状態が同じです。',
        'item-event-parent': '親項目を一意に特定できません。',
        'item-event-duplicate': '項目イベントの値が重複しています。',
        'item-event-id-mismatch': 'イベントIDが親IDと連番に対応していません。',
        'item-history-gap': '履歴の連番に欠番があります。',
        'item-history-time-order': '履歴の日時が逆順です。',
        'item-history-creation-order': '作成イベントは履歴の先頭で連番1にしてください。',
        'item-history-discontinuous': '前のイベントの状態と次のイベントの変更前の状態が一致しません。',
        'item-history-current-mismatch': '現在の状態と履歴の最終状態が一致しません。',
        'invalid-progress': "進捗は 75% のような百分率、または 3/5 のような分数で指定してください。",
        'invalid-duration': '作業時間は 25m や 1h30m のように指定してください。',
        'noncompact-duration': 'かっこ内の短縮形を推奨します。',
        'invalid-importance': '重要度は high、normal、low のいずれかを1つ指定してください。',
        'progress-event-missing': "進捗イベントに必須フィールドがありません。",
        'progress-event-repeated': "必須フィールドを1回だけ指定してください。",
        'progress-event-parent': "進捗イベントの親を一意に特定できません。",
        'progress-event-timestamp': "進捗イベントの日時を秒単位のUTC（Z）で指定してください。",
        'progress-event-sequence': "連番は正の整数で指定してください。",
        'progress-event-revision': "元のリビジョンを小文字のSHA-256で指定してください。",
        'progress-event-operation': "操作には set または delta を指定してください。",
        'progress-event-before-choice': "変更前の進捗値、または before_missing:true のいずれかを指定してください。",
        'progress-event-before-flag': "before_missing:true を1回だけ指定してください。",
        'progress-event-delta-missing': "delta には変更前の進捗値が必要です。",
        'progress-event-late-missing': "変更前の進捗を省略できるのは初回だけです。",
        'progress-event-progress-repeated': "進捗値を1回だけ指定してください。",
        'progress-event-invalid-progress': "進捗値を百分率または分数で指定してください。",
        'progress-event-duplicate': "進捗イベントの値が重複しています。",
        'progress-event-id-mismatch': "イベントIDが親IDと連番に対応していません。",
        'progress-history-gap': "進捗履歴の連番に欠番があります。",
        'progress-history-discontinuous': "前のイベントの変更後と、次のイベントの変更前の値が一致しません。",
        'progress-history-time-order': "進捗イベントの日時が逆順です。",
        'progress-history-current-mismatch': "項目の現在の進捗が最新イベントの値と一致しません。",
        errors: 'エラーがあります。',
        incomplete: '検査対象外の入力があります。完全な検査には lifetxt check を使用してください。',
        ok: '検査した範囲ではエラーは見つかりませんでした。完全な検査には lifetxt check を使用してください。',
        line: '行',
        omitted: '件の診断を省略しました。',
        labels: { error: 'エラー', warning: '警告', unsupported: '対象外' },
        'invalid-bare-value': '値が空か、引用符の使い方が正しくありません。',
        'quoted-value-separator': '閉じ引用符の後にスペースが必要です。',
        'unknown-escape': 'このエスケープは仕様で定義されていません。',
        'unclosed-quote': '引用符が閉じていません。',
        'tab-in-item': '項目行でタブは使えません。',
        'invalid-item-start': '行頭の状態・種類・タイトルを確認してください。',
        'invalid-detail': '詳細は key:value の形式で入力してください。',
        'invalid-json-detail': 'json<< と >> の間に有効なJSON値を1つ置き、値の前後に空白または改行を入れてください。',
        'json-detail-separator': '閉じ区切りの >> の後にスペースが必要です。',
        'json-integer-precision': 'JavaScriptで正確に扱える整数の範囲を超えています。lifetxt check で確認してください。',
        'input-too-large': 'UTF-8で16 KiBを超えています。',
        'unsupported-format': 'この形式バージョンは検査対象外です。',
        'dangling-line-join': '行末のバックスラッシュの後には続きの行が必要です。',
        'line-join-into-body': '縦棒で始まる本文行へはバックスラッシュで連結できません。',
        'orphan-body': '本文行の直前に項目が必要です。',
        'ambiguous-body': '本文行の前に指定できる body: は、文字列1つまでです。',
        'indent-no-parent': 'インデントの浅い親項目が見つかりません。parent: を指定するか、行頭の空白を削除してください。',
        'indent-parent-no-id': '直近の親候補に id: がありません。親候補に id: を付けるか、子項目に parent: を指定してください。',
        'invalid-date': '実在する日付を YYYY-MM-DD で指定してください。',
        'invalid-datetime': '日時を YYYY-MM-DDTHH:MM で指定してください。秒・小数秒・UTCオフセットを追加できます。',
        'invalid-date-or-datetime': '日付 YYYY-MM-DD または日時 YYYY-MM-DDTHH:MM を指定してください。',
        'invalid-time-or-datetime': '時刻 HH:MM または日時 YYYY-MM-DDTHH:MM を指定してください。',
        'detail-expects-text': '文字列の値を指定してください。',
        'detail-key-style': '詳細キーは小文字の英字で始め、小文字の英字・数字・アンダースコアで記述してください。',
        'custom-detail-key': 'カスタムキーです。入力された値は保持されます。',
        'event-end-before-start': 'イベントの終了日時が開始日時より前です。',
        'unknown-state': '既知の状態名（available、busy、away、offline、dnd、focus、sleeping、commuting、working、studying、meeting、custom）を指定してください。',
        'status-missing-from': '状態項目には開始日時が必要です。',
        'status-invalid-from': '状態項目の開始には有効な日時を指定してください。',
        'status-missing-state': '状態項目には状態名が必要です。',
        'status-invalid-to': '状態項目の終了には有効な日時を指定してください。',
        'status-closed-marker': '終了日時を指定した状態項目には [x] を推奨します。',
        'status-open-marker': '終了日時のない状態項目には [/] を推奨します。',
        'message-missing-sender': 'メッセージ項目には差出人が必要です。',
        'message-missing-recipient': 'メッセージ項目には宛先が必要です。',
        'notification-missing-boundary': '通知期間には開始と終了の両方を指定してください。',
        'notification-end-before-start': '通知の終了が開始より前です。',
        'note-marker-with-actionable-type': '[N] はノートまたは日誌の項目に推奨されます。',
        'note-item-with-workflow-marker': 'ノートと日誌には [N] を推奨します。',
        'completed-item-missing-done': '完了日時が分かる場合は done: に指定してください。',
        'done-without-completed-marker': 'done: は通常、完了済みの [x] と組み合わせます。',
        'message-workflow-marker': 'メッセージ項目には [N] 以外の状態マーカーを推奨します。',
        'invalid-repeat': 'daily、weekly、monthly、yearly、weekdays、または RRULE: を指定してください。',
        'expected-positive-integer': '1以上の整数を指定してください。',
        'invalid-rrule': 'RRULE の該当箇所の値または組み合わせを確認してください。',
        'invalid-id': '英数字で始まる半角のIDを指定してください。記号は _ . : @ / - を使用できます。',
        'invalid-reference-id': '参照先のIDは、英数字で始まる半角の値を指定してください。',
        'missing-reference': value => `ID ${JSON.stringify(value)} が入力内に見つかりません。`,
        'self-reference': value => `ID ${JSON.stringify(value)} はこの項目自身を指しています。`,
        'ambiguous-reference': value => `ID ${JSON.stringify(value)} が複数回使われており、参照先を特定できません。`,
        'reference-cycle': '参照が循環しています。',
        'completed-with-open-dependency': value => `完了済みですが、前提項目 ${JSON.stringify(value)} が未完了です。`,
        'closed-parent-with-open-children': (value, { childCount }) => `完了・取消済みの親 ${JSON.stringify(value)} に未完了の子が ${childCount} 件あります。`,
        'temporal-reference-order': value => `ID ${JSON.stringify(value)} との参照関係が、項目に記載された日付順と矛盾しています。`,
        'duplicate-id': (value, { firstLine, firstSource }) => {
            const first = firstSource === undefined ? `${firstLine}行目` : copy.fileLine(JSON.stringify(firstSource), firstLine);
            return `${JSON.stringify(value)} は ${first}で既に使われています。`;
        },
        requires: {
            shape: 'ID=state、または id/state の組、all、any でJSON条件を指定してください。all と any には条件が1つ以上必要です。',
            id: '空白を含まないIDを指定してください。',
            state: '有効な状態名か状態マーカーを1つ以上指定してください。',
            depth: '条件の入れ子は32段階までです。',
        },
    },
    en: {
        'attachment-hash-changed': value => `The SHA-256 for ${JSON.stringify(value)} differs from the recorded value.`,
        'attachment-hash-too-large': value => `${JSON.stringify(value)} includes a file exceeding the 16 MiB verification limit.`,
        'attachment-hash-unavailable': value => `Verifying ${JSON.stringify(value)} requires Web Crypto in your browser.`,
        'attachment-unreadable': value => `Could not read the content of ${JSON.stringify(value)}.`,
        'attachment-directory-limit': value => `${JSON.stringify(value)} exceeds the directory verification limit of 2,000 files or 200 MiB.`,
        'attachment-invalid-value': value => `${JSON.stringify(value)} has an invalid path or hash fragment.`,
        'attachment-folder-unavailable': value => `Select an attachment folder to check ${JSON.stringify(value)}.`,
        'attachment-outside-folder': value => `${JSON.stringify(value)} cannot be checked as a relative path inside the selected folder.`,
        'attachment-missing': value => `${JSON.stringify(value)} was not found in the selected folder.`,
        'attachment-wrong-type': value => `${JSON.stringify(value)} has the wrong kind of target.`,
        'attachment-directory-unobserved': value => `No files under ${JSON.stringify(value)} were exposed. Empty folders cannot be verified.`,
        readingFiles: 'Reading files…',
        invalidConfig: name => `${name} has invalid configuration. Check the JSON object and ID key.`,
        tooManyFiles: limit => `Select up to ${limit} files.`,
        fileTooLarge: name => `${name} exceeds 16 KiB.`,
        fileReadError: name => `Could not read ${name} as UTF-8.`,
        fileLine: (name, line) => `${name}, line ${line}`,
        'item-event-missing': 'Required item event fields are missing.',
        'item-event-cardinality': 'Specify each required field exactly once.',
        'item-event-type': 'Unsupported item event type.',
        'item-event-payload': 'Specify each required payload field exactly once.',
        'item-event-unknown-field': 'This item event has fields outside its schema.',
        'item-event-repeated': 'Item event fields must not repeat.',
        'item-event-timestamp': 'Use a normalized UTC timestamp with seconds and Z.',
        'item-event-sequence': 'Use a positive sequence number.',
        'item-event-revision': 'Use a lowercase SHA-256 source revision.',
        'item-event-field': 'Unsupported field value for this event type.',
        'item-event-schedule-value': 'Give each side either a value or a missing flag.',
        'item-event-unchanged-status': 'The event must change the status.',
        'item-event-parent': 'The parent does not resolve to exactly one item.',
        'item-event-duplicate': 'An item event value is duplicated.',
        'item-event-id-mismatch': 'The event ID does not match its parent and sequence.',
        'item-history-gap': 'The item event sequence has gaps.',
        'item-history-time-order': 'The item event timestamps go backwards.',
        'item-history-creation-order': 'A creation event must be first, at sequence 1.',
        'item-history-discontinuous': 'The recorded status is discontinuous.',
        'item-history-current-mismatch': 'The current status differs from the last recorded status.',
        'invalid-progress': "Use a percentage such as 75% or a fraction such as 3/5.",
        'invalid-duration': 'Use a duration such as 25m or 1h30m.',
        'noncompact-duration': 'Use the suggested compact duration.',
        'invalid-importance': 'Specify exactly one importance value: high, normal, or low.',
        'progress-event-missing': "The progress event is missing required fields.",
        'progress-event-repeated': "Specify each required field exactly once.",
        'progress-event-parent': "The progress event parent does not resolve to exactly one item.",
        'progress-event-timestamp': "Use a normalized UTC timestamp with seconds and Z.",
        'progress-event-sequence': "Use a positive integer for the event sequence.",
        'progress-event-revision': "Use a lowercase SHA-256 hash for the source revision.",
        'progress-event-operation': "Use set or delta as the operation.",
        'progress-event-before-choice': "Specify either a previous progress value or before_missing:true.",
        'progress-event-before-flag': "Specify before_missing:true exactly once.",
        'progress-event-delta-missing': "A delta event needs a previous progress value.",
        'progress-event-late-missing': "Only the first event may start without a previous progress value.",
        'progress-event-progress-repeated': "Specify the progress value exactly once.",
        'progress-event-invalid-progress': "Use a percentage or fraction for the progress value.",
        'progress-event-duplicate': "This progress event value is duplicated.",
        'progress-event-id-mismatch': "The event ID does not match the parent and sequence.",
        'progress-history-gap': "The progress history sequence has gaps.",
        'progress-history-discontinuous': "The previous event’s result does not match the next event’s starting value.",
        'progress-history-time-order': "The progress event timestamps go backwards.",
        'progress-history-current-mismatch': "The item’s current progress does not match the latest event.",
        errors: 'Errors found.',
        incomplete: 'Some input was not checked. Use lifetxt check for full validation.',
        ok: 'No errors found in the checked input. Use lifetxt check for full validation.',
        line: 'Line',
        omitted: 'additional diagnostics omitted.',
        labels: { error: 'Error', warning: 'Warning', unsupported: 'Unchecked' },
        'invalid-bare-value': 'A value is empty or uses quotes incorrectly.',
        'quoted-value-separator': 'A space is required after a closing quote.',
        'unknown-escape': 'This escape is not defined in the format.',
        'unclosed-quote': 'A quote is not closed.',
        'tab-in-item': 'Tabs are not allowed in item lines.',
        'invalid-item-start': 'Check the leading status, type, and title.',
        'invalid-detail': 'Write details as key:value.',
        'invalid-json-detail': 'Write one valid JSON value with whitespace around it between json<< and >>.',
        'json-detail-separator': 'Add a space after the closing >> before the next detail.',
        'json-integer-precision': 'This integer exceeds the JavaScript safe integer range. Use lifetxt check.',
        'input-too-large': 'Input exceeds 16 KiB in UTF-8.',
        'unsupported-format': 'This format version is outside the checked scope.',
        'dangling-line-join': 'A trailing backslash must be followed by another line.',
        'line-join-into-body': 'A backslash cannot join into a pipe-prefixed body line.',
        'orphan-body': 'A body line needs a preceding item.',
        'ambiguous-body': 'A body line can follow at most one text body: value.',
        'indent-no-parent': 'No less-indented parent item was found. Add parent: or move the item to column 1.',
        'indent-parent-no-id': 'The nearest less-indented item has no id:. Give it an id: or specify parent: on the child.',
        'invalid-date': 'Enter a valid calendar date in YYYY-MM-DD format.',
        'invalid-datetime': 'Enter a datetime in YYYY-MM-DDTHH:MM format, optionally with seconds, fractional seconds, and a UTC offset.',
        'invalid-date-or-datetime': 'Enter a date in YYYY-MM-DD format or a datetime in YYYY-MM-DDTHH:MM format.',
        'invalid-time-or-datetime': 'Enter a time in HH:MM format or a datetime in YYYY-MM-DDTHH:MM format.',
        'detail-expects-text': 'Enter a text value.',
        'detail-key-style': 'Start the detail key with a lowercase letter and use lowercase letters, digits, and underscores.',
        'custom-detail-key': 'This custom detail key and its values are preserved.',
        'event-end-before-start': 'The event ends before it starts.',
        'unknown-state': 'Use a known state: available, busy, away, offline, dnd, focus, sleeping, commuting, working, studying, meeting, or custom.',
        'status-missing-from': 'A status item needs a start datetime.',
        'status-invalid-from': 'Use a valid start datetime for the status item.',
        'status-missing-state': 'A status item needs a state name.',
        'status-invalid-to': 'Use a valid end datetime for the status item.',
        'status-closed-marker': 'Use [x] when a status item has an end datetime.',
        'status-open-marker': 'Use [/] when a status item has no end datetime.',
        'message-missing-sender': 'A message item needs a sender.',
        'message-missing-recipient': 'A message item needs a recipient.',
        'notification-missing-boundary': 'Specify both a start and an end for the notification period.',
        'notification-end-before-start': 'The notification period ends before it starts.',
        'note-marker-with-actionable-type': '[N] is recommended for note and journal items.',
        'note-item-with-workflow-marker': 'Use [N] for a note or journal item.',
        'completed-item-missing-done': 'Add done: if the completion date or time is known.',
        'done-without-completed-marker': 'Use done: with the completed [x] marker.',
        'message-workflow-marker': 'Use a workflow status marker for a message item.',
        'invalid-repeat': 'Use daily, weekly, monthly, yearly, weekdays, or RRULE:.',
        'expected-positive-integer': 'Enter an integer of 1 or greater.',
        'invalid-rrule': 'Check the value or combination for the indicated RRULE part.',
        'invalid-id': 'Enter an ASCII ID starting with a letter or digit. Allowed punctuation is _ . : @ / -.',
        'invalid-reference-id': 'Enter an ASCII reference ID starting with a letter or digit.',
        'missing-reference': value => `ID ${JSON.stringify(value)} was not found in the input.`,
        'self-reference': value => `ID ${JSON.stringify(value)} refers to this item.`,
        'ambiguous-reference': value => `ID ${JSON.stringify(value)} occurs more than once, so the target is ambiguous.`,
        'reference-cycle': 'The references form a cycle.',
        'completed-with-open-dependency': value => `This item is completed, but prerequisite ${JSON.stringify(value)} is still open.`,
        'closed-parent-with-open-children': (value, { childCount }) => `Completed or canceled parent ${JSON.stringify(value)} has ${childCount} open child items.`,
        'temporal-reference-order': value => `The relation to ID ${JSON.stringify(value)} conflicts with the items’ calendar date order.`,
        'duplicate-id': (value, { firstLine, firstSource }) => {
            const first = firstSource === undefined ? `on line ${firstLine}` : `at ${copy.fileLine(JSON.stringify(firstSource), firstLine)}`;
            return `${JSON.stringify(value)} first appears ${first}.`;
        },
        requires: {
            shape: 'Use ID=state or a JSON condition with id and state, all, or any. An all or any group needs at least one condition.',
            id: 'Enter a nonempty ID without whitespace.',
            state: 'Enter one or more valid state names or status markers.',
            depth: 'Conditions can be nested up to 32 levels.',
        },
    },
};

const lang = document.documentElement.lang;
const copy = messages[lang];
const input = document.getElementById('input');
const button = document.getElementById('check');
const loadSample = document.getElementById('load-sample');
const files = document.getElementById('files');
const clearFiles = document.getElementById('clear-files');
const config = document.getElementById('checker-config');
const clearConfig = document.getElementById('clear-config');
const folder = document.getElementById('attachment-folder');
const clearFolder = document.getElementById('clear-folder');
const verifyHashes = document.getElementById('verify-attachment-hashes');
const status = document.getElementById('status');
const output = document.getElementById('output');

function clearResult() {
    status.textContent = '';
    output.textContent = '';
}

let selectionRevision = 0;

function syncInputs() {
    const hasFiles = files.files.length > 0;
    input.disabled = hasFiles;
    loadSample.disabled = hasFiles || input.value !== '';
    clearFiles.disabled = !hasFiles;
    clearConfig.disabled = !config.files.length;
    clearFolder.disabled = !folder.files.length;
}

function resetCheck() {
    selectionRevision++;
    button.disabled = false;
    clearResult();
    syncInputs();
}

files.addEventListener('change', resetCheck);
clearFiles.addEventListener('click', () => {
    files.value = '';
    resetCheck();
    input.focus();
});

config.addEventListener('change', resetCheck);
clearConfig.addEventListener('click', () => {
    config.value = '';
    resetCheck();
    config.focus();
});
folder.addEventListener('change', resetCheck);
verifyHashes.addEventListener('change', resetCheck);
clearFolder.addEventListener('click', () => {
    folder.value = '';
    resetCheck();
    folder.focus();
});
input.addEventListener('input', resetCheck);
loadSample.addEventListener('click', () => {
    if (loadSample.disabled) return;
    input.value = loadSample.dataset.sample;
    resetCheck();
    input.focus();
});
window.addEventListener('pagehide', () => {
    input.value = '';
    files.value = '';
    config.value = '';
    folder.value = '';
    verifyHashes.checked = false;
    resetCheck();
});

function relativeAttachmentPath(path) {
    if (/^(?:\/|~|[a-z]:)/i.test(path)) return null;
    const parts = [];
    for (const part of path.split('/')) {
        if (!part || part === '.') continue;
        if (part === '..') {
            if (!parts.length) return null;
            parts.pop();
        } else {
            parts.push(part);
        }
    }
    return parts.join('/');
}

const MAX_HASH_BYTES = 16 * 1024 * 1024;

async function sha256(bytes) {
    const hash = await globalThis.crypto.subtle.digest('SHA-256', bytes);
    return Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, '0')).join('');
}

async function fileHash(file, hashes, revision) {
    if (hashes.has(file)) return hashes.get(file);
    const bytes = await file.arrayBuffer();
    if (revision !== selectionRevision) return;
    const hash = await sha256(bytes);
    hashes.set(file, hash);
    return hash;
}

function compareBytes(left, right) {
    for (let index = 0; index < Math.min(left.length, right.length); index++) {
        if (left[index] !== right[index]) return left[index] - right[index];
    }
    return left.length - right.length;
}

function directoryEntries(files, directory) {
    const prefix = directory ? `${directory}/` : '';
    const entries = [];
    const encoder = new TextEncoder();
    for (const [path, file] of files) {
        if (!path.startsWith(prefix)) continue;
        const name = path.slice(prefix.length);
        if (name.split('/').some(part => DIRECTORY_IGNORES.includes(part))) continue;
        entries.push({ name, order: encoder.encode(name), file });
        if (entries.length > MAX_DIRECTORY_FILES) break;
    }
    return entries;
}

async function verifyAttachmentHash(files, relative, key, digest, hashes, revision) {
    const entries = key === 'dir' ? directoryEntries(files, relative) : [{ file: files.get(relative) }];
    if (key === 'dir' && (entries.length > MAX_DIRECTORY_FILES ||
        entries.reduce((size, { file }) => size + file.size, 0) > MAX_DIRECTORY_BYTES)) {
        return { code: 'attachment-directory-limit', severity: 'unsupported' };
    }
    if (entries.some(({ file }) => file.size > MAX_HASH_BYTES)) {
        return { code: 'attachment-hash-too-large', severity: 'unsupported' };
    }
    if (!globalThis.crypto?.subtle) {
        return { code: 'attachment-hash-unavailable', severity: 'unsupported' };
    }
    try {
        let hash;
        if (key === 'dir') {
            entries.sort((left, right) => compareBytes(left.order, right.order));
            const manifest = [];
            for (const { file, name } of entries) {
                const contentHash = await fileHash(file, hashes, revision);
                if (revision !== selectionRevision) return;
                manifest.push(`${name}\0${contentHash}\n`);
            }
            hash = await sha256(new TextEncoder().encode(manifest.join('')));
        } else {
            hash = await fileHash(entries[0].file, hashes, revision);
            if (revision !== selectionRevision) return;
        }
        const actual = hash.slice(0, digest.length);
        if (actual !== digest) return { code: 'attachment-hash-changed', part: `SHA-256 ${actual}` };
    } catch {
        return { code: 'attachment-unreadable' };
    }
}

async function checkFolderAttachments(result, revision) {
    const selectedFiles = new Map();
    const hashes = new Map();
    const directories = new Set();
    for (const file of folder.files) {
        const parts = file.webkitRelativePath.split('/').slice(1);
        if (!parts.length) continue;
        selectedFiles.set(parts.join('/'), file);
        parts.pop();
        while (parts.length) {
            const directory = parts.join('/');
            if (directories.has(directory)) break;
            directories.add(directory);
            parts.pop();
        }
    }
    if (selectedFiles.size) directories.add('');

    for (const { details, source, line } of result.items) {
        for (const [key, values] of details) {
            if (key !== 'file' && key !== 'dir') continue;
            for (const value of values) {
                if (typeof value !== 'string') continue;
                const parsed = splitAttachmentValue(value);
                const relative = parsed === null ? null : relativeAttachmentPath(parsed.path);
                let severity = 'warning';
                let code;
                let part;
                if (parsed === null) code = 'attachment-invalid-value';
                else if (!selectedFiles.size) {
                    code = 'attachment-folder-unavailable';
                    severity = 'unsupported';
                } else if (relative === null) {
                    code = 'attachment-outside-folder';
                    severity = 'unsupported';
                } else if (key === 'file' ? directories.has(relative) : selectedFiles.has(relative)) {
                    code = 'attachment-wrong-type';
                } else if (key === 'file' && !selectedFiles.has(relative)) {
                    code = 'attachment-missing';
                } else if (key === 'dir' && !directories.has(relative)) {
                    code = 'attachment-directory-unobserved';
                    severity = 'unsupported';
                } else if (verifyHashes.checked && parsed.digest) {
                    const problem = await verifyAttachmentHash(selectedFiles, relative, key, parsed.digest, hashes, revision);
                    if (revision !== selectionRevision) return;
                    if (problem) ({ code, severity = 'warning', part } = problem);
                }
                if (code === undefined) continue;
                result.incomplete ||= severity === 'unsupported';
                result.diagnosticCount++;
                if (result.diagnostics.length < MAX_DIAGNOSTICS) {
                    result.diagnostics.push({ severity, code, source, line, key, value, part });
                }
            }
        }
    }
}

function displayResult(result) {
    const summaries = [];
    if (result.hasErrors) summaries.push(copy.errors);
    if (result.incomplete) summaries.push(copy.incomplete);
    status.textContent = summaries.length ? summaries.join(' ') : copy.ok;

    const lines = result.diagnostics.map(diagnostic => {
        const { severity, code, line, key, part, value, path, source, field } = diagnostic;
        const { code: coreCode } = diagnosticContract(diagnostic);
        const location = line === undefined
            ? (lang === 'ja' ? '設定' : 'Configuration')
            : source === undefined
                ? (lang === 'ja' ? `${line}${copy.line}` : `${copy.line} ${line}`)
                : copy.fileLine(JSON.stringify(source), line);
        const isRequirement = code === 'invalid-requires';
        const fieldLabel = key ? `${key}: ${part && !isRequirement ? `[${part}] ` : ''}` : field ? `${field}: ` : '';
        let message = isRequirement ? copy.requires[part] : copy[code] ?? diagnostic.message;
        if (typeof message === 'function') message = message(value, diagnostic);
        if (path) message += ` ${path.map(id => JSON.stringify(id)).join(' → ')}`;
        return `${location} · ${copy.labels[severity]} · ${coreCode ?? code} · ${fieldLabel}${message ?? code}`;
    });
    const hidden = result.diagnosticCount - result.diagnostics.length;
    if (hidden) lines.push(lang === 'ja' ? `${hidden}${copy.omitted}` : `${hidden} ${copy.omitted}`);
    output.textContent = lines.join('\n');
}

async function readSelection(file, decoder, revision) {
    const name = JSON.stringify(file.name);
    if (file.size > MAX_BYTES) {
        status.textContent = copy.fileTooLarge(name);
        return;
    }
    try {
        const bytes = await file.arrayBuffer();
        if (revision === selectionRevision) return decoder.decode(bytes);
    } catch {
        if (revision === selectionRevision) status.textContent = copy.fileReadError(name);
    }
}

button.addEventListener('click', async () => {
    const settingsFile = config.files[0];
    clearResult();
    const selected = Array.from(files.files);
    if (selected.length > MAX_FILES) {
        status.textContent = copy.tooManyFiles(MAX_FILES);
        return;
    }
    const revision = selectionRevision;
    button.disabled = true;
    status.textContent = copy.readingFiles;
    try {
        const decoder = new TextDecoder('utf-8', { fatal: true });
        let options;
        if (settingsFile) {
            const text = await readSelection(settingsFile, decoder, revision);
            if (text === undefined || revision !== selectionRevision) return;
            try {
                options = parseCheckerConfig(text);
            } catch {
                status.textContent = copy.invalidConfig(JSON.stringify(settingsFile.name));
                return;
            }
        }

        const documents = [];
        for (const file of selected) {
            const text = await readSelection(file, decoder, revision);
            if (text === undefined || revision !== selectionRevision) return;
            documents.push({ source: file.name, text });
        }
        const result = documents.length ? parseDocuments(documents, options) : parse(input.value, options);
        await checkFolderAttachments(result, revision);
        if (revision === selectionRevision) displayResult(result);
    } finally {
        if (revision === selectionRevision) button.disabled = false;
    }
});
button.disabled = false;
files.disabled = false;
config.disabled = false;
verifyHashes.disabled = false;
folder.disabled = !('webkitdirectory' in folder);
syncInputs();
