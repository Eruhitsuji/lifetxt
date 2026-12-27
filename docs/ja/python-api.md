# Python ライブラリ API

Python 3.10 以上のアプリケーションから、CLI・Web・MCP サーバーを起動せず
lifetxt を利用できます。この API を含むリリースをインストールします。

```sh
python -m pip install lifetxt
```

公開インターフェースは `import lifetxt` です。以下の API は従来の Core
インターフェースに追加されます。未文書化の内部モジュールや従来の連携機能の
初期化処理は、安定したライブラリ契約の対象外です。Web extras は不要です。

## メモリ上のテキストを処理する

```python
import lifetxt

text = '[ ] T "資料作成" id:report due:2027-01-05\n'
parsed = lifetxt.parse_text(text)
items, diagnostics = parsed
print(items[0].title)
print(parsed.format_version_state)  # unversioned / current / unsupported

for diagnostic in lifetxt.check_text(text):
    print(diagnostic.code, diagnostic.severity, diagnostic.message)

matches, query_diagnostics = lifetxt.run_query(items, "type:task open")
if query_diagnostics:
    print(query_diagnostics)  # 検索条件の警告・エラー（辞書）
else:
    print([item.to_dict() for item in matches])

result = lifetxt.convert_text("life", "json", text)
print(result.content)
print(result.item_count)
```

- `parse_line(line, line_no=1)` はアイテム（または None）と診断を返します。
  `parse_text(text, id_key="id", check_ids=True, check_references=True)`
  は (アイテム一覧, 診断一覧) として展開できる `ParseResult` を返します。
  ディレクティブや Format バージョンも確認できます。エラー時には部分的な
  アイテムが返ることがあります。
- `check_text(text, **options)` は Core の解析・意味検証の診断一覧を返します。
  CLI のワークスペース全体の検査とは異なります。未対応の書式宣言は別途
  バージョン情報を確認してください。`Item` と `Diagnostic` は `to_dict()`
  で辞書化できます。
- `run_query(items, query_text, config=None, sort=None, order="asc", limit=None)`
  は [Query 言語](query.md) による検索結果と診断を返します。不明な検索条件を
  警告付きで無視する場合があるため、必ず診断を確認してください。
- `convert_text(source_format, target_format, content, **options)` は
  `ConversionResult`（content、item_count、diagnostics）を返します。
  `conversion_capabilities()` で対応組合せ（life、JSON、JSONL、CSV、
  一部 ICS/todo 等）を確認できます。非対応・情報損失を伴う変換は
  `ConversionError` を送出します。
- `item_to_line(item)`、`items_to_json(items, pretty=False)`、
  `items_to_jsonl(items)` はシリアライズ用です。ファイルに書き込まず、
  コメント等を含む文書全体の完全な往復変換を保証するものではありません。

## ローカルファイルを利用する

```python
from pathlib import Path
import lifetxt

life = lifetxt.LifeFile(Path("my.life.txt"), create=True)
task = life.add(
    "task", "資料作成",
    details={"id": "report", "due": "2027-01-05", "tag": ["work", "writing"]},
)
print(task.to_dict())

for item in life.query("type:task open", sort="due"):
    print(item.title, item.details.get("due"))

life.update("report", status="done", details={"done": "2027-01-05"})
print(life.get("report").status)  # [x]
print(life.convert("json").content)  # テキストを返し、ファイルには出力しない
```

例は新しいディレクトリで実行してください。`create=True` はファイルが
存在しない場合に、明示的な add に限り作成を許可します。開くだけでは作成
しません。親ディレクトリは必要です。`create` を省略すると、対象が存在
しない場合はエラーになります。

| メソッド・プロパティ | 内容 |
| --- | --- |
| `path`、`exists`、`text`、`revision` | 解決済みパス、スナップショットの存在、BOM を除く本文、内容のリビジョン |
| `parse()`、`check()` | Core の解析結果・診断（エラーのある本文も調べられる） |
| `items()`、`get(item_id)` | 読み込み済みのアイテム一覧・完全一致 ID の取得（該当なしは None） |
| `query(expression, *, config=None, sort=None, order="asc", limit=None)` | 検索結果（診断がある検索条件は拒否） |
| `convert(target_format, **options)` | 読み込み済み本文のメモリ上の変換 |
| `add(kind, title, *, status=None, details=None)` | 追加して Item を返す（ID 省略時は自動生成） |
| `update(item_id, *, status=None, kind=None, title=None, details=None)` | 完全一致 ID の更新・更新後の Item を返す |
| `reload()` | 現在のファイルを明示的に再読み込み（self を返す） |

種類・状態の記号と Core の別名（task、note、done、open 等）が使えます。
状態を省略すると Note/Journal は `[N]`、それ以外は `[ ]` になります。
details の各値には単一値またはリスト（複数値）を指定でき、JSON オブジェクト・
入れ子の値は既存のシリアライザの規則に従います。更新時に指定しないキーは保持し、
None や空リストを指定したキーは削除します。完了状態への更新だけでは
`done:` 日付を自動推測しないため、必要なら明示してください。
返された Item を直接変更してもファイルには保存されません。

## リビジョンとエラー

`LifeFile` は**読み込み時点のスナップショット**です。更新成功時には
リビジョンを更新し、全書き込みで共通ロック内の内容リビジョンを照合します。
他のプロセスがファイルを変更していた場合、上書きせず
`MutationConflict` を送出します。

```python
try:
    life.update("report", details={"priority": "high"})
except lifetxt.MutationConflict:
    life.reload()
    print("ファイルが変わりました。再試行する前に状態を確認してください。")
```

競合時は変更内容を確認せず自動再試行しないでください。

- `LifeFileError`（ValueError）：不正・曖昧な文書、更新対象なし、重複 ID、
  未対応書式、表現不能なアイテム、対象外操作など。diagnostics に Core 診断が
  含まれる場合があります。
- `QueryError`（ValueError）：検索診断（辞書のタプル）。
- `MutationError`（`MutationConflict`、`LockTimeout` を含む）：
  ストレージ・競合関連のエラー。通常のファイルシステム例外も発生し得ます。
- `ConversionError`：非対応・不正・情報損失を伴う変換。

## 対応範囲と安全性

- 明示指定した UTF-8 のローカル単一ファイルに対応します。既存 BOM と統一された
  LF/CRLF を保持します。混在改行・CR 単独のファイルは読み込み可能ですが書き込みは
  拒否します。コメントや他のレコードを維持し、変更対象は正規形式で再シリアライズ
  します。未対応・曖昧な書式宣言、解析エラー、重複 ID は厳密な読み書きを拒否します。
  その他の警告は check() で確認でき、編集対象の日付・時刻・ID/参照の不正警告も
  書き込み時に拒否します。
- 追加と対応可能な更新遷移は、アイテムと Native History のイベントを同一更新で
  記録します。イベントは通常のアイテムでもあるので、無条件の一覧・変換出力に
  含まれます。必要に応じて種類や Query で絞り込めます。
- 共通の検証・ロック・アトミックなリビジョン照合・完全一致 ID による更新を利用。
  削除、ID 改名、チケット・履歴・手順等の特殊な `record:` レコードの汎用更新
  には対応しません。
- 呼出元が信頼できる書き込み可能な普通のファイルを選ぶ責任を持ちます。設定の自動検索、
  ワークスペース全体の ID 検査、サーバー権限、生成ファイル／読み取り専用ロールの制御、
  リモート認証は行いません。管理されたワークスペースやチケット、手順、リモートサーバー、
  その他専用操作は適切な CLI/Personal API を利用してください。
  書き込み元間の調整が必要で、スレッド間では別の LifeFile インスタンスを使い、
  複数ファイルのトランザクションやバックアップの代替にはしないでください。
- ネットワーク通信や CLI のサブプロセス実行は行いません。

## スケジュール・次のアクション・優先度

Phase 3 の API は既存 CLI と同じ Core の機能を利用します。反復予定、依存関係、
統計やレポートの計算処理を独自に再実装するものではありません。

```python
from datetime import date
import lifetxt

life = lifetxt.LifeFile("life.txt")
for row in life.agenda(date(2027, 1, 4), date(2027, 1, 10),
                       timezone="Asia/Tokyo", open_only=True):
    print(row["when"], row["title"], row["matches"])

for item in life.next_actions(limit=5, project="work"):
    print(item.title)

matrix = life.priority_matrix(timezone="Asia/Tokyo",
                              reference_time="2027-01-05T09:00",
                              include_priority=True)
print(matrix["Q1"])
```

agenda の開始・終了は Python の date/datetime または ISO 日付・日時文字列を
指定します。終了が日付ならその日全体を含み、日時なら終了時刻は含みません。
反復予定の展開と既存 Core の上限を維持します。明示オフセットの比較には共通の
時刻比較ポリシーを使用し、存在しない・曖昧なローカル時刻の日時境界は拒否します。
open_only は読み込み済み全体でブロッカーを計算してから結果を絞り込みます。

next_actions は予定行ではなく Item の一覧を返します。依存関係を読み込み済み
全件から解決してから project/assignee/limit を適用します。limit は正の整数か
None（上限なし）です。

予定・レビュー・優先度・レポートの LifeFile API は、明示指定 timezone、
ファイルの timezone ディレクティブ、ホスト時刻帯の順で既存の解決方針を利用します。
メモリ上の API は明示指定またはホスト時刻帯を使用します。呼び出し後は時刻帯の
コンテキストを復元します。再現可能な計算には基準日・基準時刻を明示してください。

## 統計・習慣・レビュー

```python
summary = life.stats("2027-01-01", "2027-01-31", group="weekly")
print(summary["tasks"], summary["by_project"])
print(life.habit_stats("2027-01-01", "2027-01-31"))

# reading はこの ID を持つ既存の通常の H アイテム
life.log_habit("reading", date(2027, 1, 5))

review = life.review("2027-01-04", "2027-01-10",
                     reference_date="2027-01-10")
print(review["completed_tasks"], review["habits"])
```

統計・習慣統計は CLI の既存モデル（達成率、集計単位別の値、気分、連続日数、
スパークライン等）を返します。期間は両端を含む date または YYYY-MM-DD で、
最大3660日です。group は daily / weekly / monthly を指定します。
元のレコードに記された暦日の抽出・従来のレビュー集計定義を維持するため、
timezone を変更しても全記録の暦日を別の時刻帯で再計算するわけではありません。
レビューの reference_date は当日依存の集計項目の基準日です。

log_habit(item_id, day) は通常の H アイテムに日付のみの done: を1件追記し、
状態と過去の done: を保持します。通常の update() と同じ検証・リビジョン照合で
更新するため、既存の習慣日付解釈による同日重複、対象なし・種類違いの ID、
特殊 record、古いスナップショットからの上書きを拒否します。
強制重複記録や反復 Task の次回インスタンス生成は行いません。

## メモリ上のレポート生成

```python
options = dict(
    period="weekly",
    anchor_date="2027-01-05",
    timezone="Asia/Tokyo",
    generated_at="2027-01-05T09:00+09:00",
    sections=[
        {"type": "review"},
        {"type": "stats", "group": "daily"},
        {"type": "planning", "horizon_days": 14},
        {"type": "recent", "lookback_days": 7},
    ],
    compare="previous",
)
model = life.report_model(**options)
print(life.report(output_format="markdown", **options))
json_text = lifetxt.render_report(model, "json")
html_text = lifetxt.render_report(model, "html")
```

Python 専用の独自スキーマではなく既存の Report v2 モデルを使用します。
period は daily / weekly / monthly を指定し、anchor_date を省略した場合は
選択した時刻帯の生成日が基準です。generated_at（ISO 日時または datetime）を
明示すると再現可能なレポートになります。sections 省略時は private なら
review、stats、agenda、next-actions、external なら stats のみです。name/title、
scope（project、tag、type、open、status、person）も指定できます。前期間比較と
各セクションの従来の集計定義を維持します。

メモリ上の対象セクション：review、stats、agenda、project-health、next-actions、
health、priority-matrix、planning、recent。オプション・scope・期間・比較・
audience は検証します。別途設定された保存領域を利用する可能性のある inbox、
command-center は対象外です。設定の自動検索、レポートファイルの自動作成、
メール送信、ネットワーク送信は行いません。external は既存 Report v2 の集計限定
セクションとマスキング処理を維持します。外部共有前に内容を確認してください。
ReportError（ValueError）はレポート契約のエラーです。出力は Markdown / JSON /
HTML の3形式です。

## Phase 3 API 一覧

集計メソッドは読み込み済みのスナップショットだけを参照し、log_habit のみが
書き込み操作です。対応する lifetxt の関数はファイルの代わりに解析済み Item の
イテラブルを受け取ります。渡す前に解析診断を確認してください。

| LifeFile メソッド | メモリ上の lifetxt 関数 | 戻り値 |
| --- | --- | --- |
| `agenda(start, end, *, timezone=None, open_only=False)` | `get_agenda(items, ...)` | 予定レコード辞書の一覧 |
| `next_actions(*, limit=None, project=None, assignee=None)` | `get_next_actions(items, ...)` | Item 一覧 |
| `stats(start, end, *, group="daily")` | `get_stats(items, ...)` | 統計辞書 |
| `habit_stats(start, end, *, group="daily")` | `get_habit_stats(items, ...)` | 習慣統計一覧 |
| `review(start, end, *, project=None, reference_date=None, timezone=None)` | `get_review(items, ...)` | レビュー辞書 |
| `priority_matrix(*, reference_time=None, timezone=None, quadrant=None, include_priority=False, include_horizon=False)` | `get_priority_matrix(items, ...)` | 優先度分類辞書 |
| `report_model(*, timezone=None, **options)` | `build_report(items, *, period="weekly", anchor_date=None, sections=None, timezone=None, generated_at=None, compare=None, scope=None, name="python-report", title=None, audience="private")` | Report v2 モデル |
| `report(*, output_format="markdown", timezone=None, **options)` | `render_report(model, output_format="markdown")`（先にモデル作成） | レポート文字列 |
| `log_habit(item_id, day)` | 対象外（ファイルの明示更新） | 更新後の習慣 Item |

ワークスペース全体の集計、リモートサーバー操作、設定に依存する Inbox、
レポートの配信、専用の反復タスク完了処理は単一ファイル API の範囲外です。

## Phase 4: 複数ファイルのワークスペース

既存のワークスペース設定を利用します。JSON の設定ファイルを明示的に指定し、
相対パスは設定ファイルのディレクトリを基準に解決されます。例えば次の設定です。

```json
{
  "workspaces": {
    "work": {
      "sources": [
        {"path": "tasks.life.txt", "required": true},
        {"path": "notes.life.txt", "role": "readonly"},
        {"path": "archive.life.txt", "role": "archive"}
      ]
    }
  }
}
```

```python
import lifetxt

work = lifetxt.LifeWorkspace("workspace.json", workspace="work")
print(work.name, work.revision, work.source_revisions)
print(work.manifest["diagnostics"])
for item in work.next_actions(limit=5):
    print(item.source, item.title)
print(work.query("type:task open"))
print(work.stats("2027-01-01", "2027-01-31", group="weekly"))
print(work.report(period="weekly"))
work.reload()
```

- `LifeWorkspace(config_path, *, workspace=None, include_hidden=False,
  max_bytes=64*1024*1024)` は指定したワークスペース、または設定上の
  デフォルトを読み込みます。従来のトップレベル paths も対応します。
  デフォルト表示対象のみを読み込み、アーカイブや生成ファイル等の非表示
  ソースも必要な場合は `include_hidden=True` を明示します。
- `paths`、`source_revisions`、`revision`、`name`、`manifest`、
  `items()`、`get(id)`、`check()`、`query(expression, *,
  sort=None, order="asc", limit=None)` と、Phase 3 の読み取り専用の
  集計・レポートを利用できます。Item にはソースパスが入り、
  選択されたファイル全体で重複ID・参照を確認します。所在不明の依存先を
  実施可能とは扱いません。manifest はローカルパスを含むため、外部共有には適しません。
- タイムゾーンは明示指定、優先順で最初の選択ソースのディレクティブ、
  設定のデフォルト、ホストの順で解決します。日付集計は従来の Core の意味を保ちます。
- 任意の未作成ファイルは未存在として扱い、必須ファイルの欠落や曖昧な
  ソースの解決を拒否します。非対応書式や重複IDもアイテム操作では拒否します。
  対応範囲は標準の id: と life 形式です。検証エラーは WorkspaceError
  （LifeFileError の派生）、I/O や読込上限エラーも発生し得ます。
- `reload()` は設定とソースを再読込します。revision は読み込んだ
  設定・選択・ソースの識別値であり、サーバーの更新トークンではありません。
  複数ファイルを一括してアトミックに読み書きする機能ではありません。
  設定は信頼できるローカル入力を使用し、書き込みや自動同期は行いません。

## Phase 4: リモートサーバーへの接続

サーバー側で [Remote Safe Mode](remote.md) と認証用のプリンシパルを構成しておきます。
通常の Web UI 用 API ではなく、既存の認証付き Remote Safe Mode API を利用します。
実行環境の環境変数に有効な Bearer トークンを設定し、コードやリポジトリには
トークンを記載しないでください。

```python
import lifetxt

remote = lifetxt.RemoteClient(
    "https://lifetxt.example.com",
    token_env="LIFETXT_REMOTE_TOKEN",
)
print(remote.session())
snapshot = remote.snapshot()
print(snapshot["revision"])
print(remote.items(project="work", open_only=True, limit=10)["data"])
print(remote.agenda(after="2027-01-01", before="2027-01-07")["data"])
print(remote.next_actions(limit=5)["data"])
```

`RemoteClient(url, *, token_env="LIFETXT_REMOTE_TOKEN",
protocol_version=2, timeout=20, allow_writes=False)` は初期化時に通信せず、
明示的にメソッドを呼んだ時にサーバーへ接続します。レスポンスはサーバー側の
JSON 契約（ローカル Item ではない）です。通信は HTTPS、または
`127.0.0.1` / `[::1]` 等のループバックIPリテラルへの HTTP のみ許可します。
TLS 検証を無効にせず、リダイレクトや環境プロキシは利用しません。
ソケットタイムアウトは正の値で最大120秒、レスポンスは16 MiBまでです。
単純なパスプレフィックス付きのベースURLにも対応します。
トークン、プロファイル、キャッシュ、取得したデータをファイルに保存しません。

| メソッド | 取得する内容 |
| --- | --- |
| `capabilities()`, `session()`, `snapshot()`, `diagnostics()`, `resources()` | サーバー機能・認証情報・スナップショット・診断・資源一覧 |
| `items(**params)`, `agenda(**params)`, `next_actions(**params)` | アイテム・予定・次のアクション |
| `search(q, **params)`, `notes(**params)`, `tickets(**params)` | 検索・ノート・チケット |
| `projects()`, `ticket_detail(item_id)` | プロジェクト・チケット詳細 |
| `resource(name, **params)` | 既知の Remote 資源（links、status、ticket-report 等も含む） |

実際の取得範囲・権限・絞り込みはサーバーで決まります。

### 明示的なリモート書き込み

サーバー側の Remote プロトコル v2、`remote.item_writes_enabled`、
プリンシパルの書き込み権限が必要です。Python 側も
`allow_writes=True` として明示的に有効化します。

```python
from uuid import uuid4
import lifetxt

remote = lifetxt.RemoteClient(
    "https://lifetxt.example.com",
    allow_writes=True,
)
snapshot = remote.snapshot()
created = remote.create_item(
    "task", "資料作成",
    details={"project": ["work"]},
    revision=snapshot["revision"],
    transaction_id=str(uuid4()),
)
updated = remote.update_item(
    created["item_id"],
    title="週次資料作成",
    status="[/]",
    revision=created["revision_after"],
    transaction_id=str(uuid4()),
)
print(updated["revision_after"])
```

ID はサーバー側が割り当て、サーバーのリビジョン照合・権限・Native History の
規則が適用されます。作成時は id や特殊 record を指定しません。更新は
タイトル・状態の部分更新に限定し、マスキングされた取得結果から詳細を
再構成して上書きする事故を防ぎます。削除、管理、専用レコード・チケットの
変異、詳細の全置換は対象外です。revision と transaction_id はいずれも必須で、
競合時・タイムアウト時に自動再試行やリビジョン更新を行いません。
通信失敗の時点で既にコミットされた可能性があるため、再読込して確認するか、
同じ transaction_id と同一ペイロードの再送で確認してください。

`RemoteError`（RuntimeError の派生）では `code` と HTTP `status`
（通信エラー等は None）を参照できます。競合は通常 HTTP 409 /
REVISION_CONFLICT です。例外メッセージにトークンや生のレスポンス本文は
含めません。成功時のJSONにも個人データが含まれ得るため、外部共有に注意してください。
