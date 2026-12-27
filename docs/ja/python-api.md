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
