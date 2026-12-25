# life.txt CLI ガイド

この文書は、次のコマンドで提供される CLI の詳細な使い方を説明します。

```sh
python -m lifetxt
```

CLI は外部依存なしで動作し、UTF-8 の `life.txt`、JSON、JSONL、CSV を扱います。
多くの読み込み系コマンドは、1 つ以上の path を受け取れます。path に `-` を指定するか
path を省略すると標準入力から読み込みます。

## 1. コマンド一覧

```sh
python -m lifetxt tour
python -m lifetxt check [path ...]
python -m lifetxt integrity [path ...]
python -m lifetxt ids [path ...]
python -m lifetxt links [path ...]
python -m lifetxt sources [path ...]
python -m lifetxt notes [path ...]
python -m lifetxt convert --from FORMAT --to FORMAT [path ...]
python -m lifetxt integration list
python -m lifetxt integration preview PATH --adapter FORMAT
python -m lifetxt to-json [path ...]
python -m lifetxt to-jsonl [path ...]
python -m lifetxt to-csv [path ...]
python -m lifetxt demo [options]
python -m lifetxt markdown [path ...]
python -m lifetxt import-ics [path ...]
python -m lifetxt import [path ...]
python -m lifetxt sync-ics --url-env ENVVAR
python -m lifetxt filter [path ...]
python -m lifetxt from-json [path ...]
python -m lifetxt from-jsonl [path ...]
python -m lifetxt from-csv [path ...]
python -m lifetxt status [path ...]
python -m lifetxt notify [path ...]
python -m lifetxt agenda [path ...]
python -m lifetxt assist [options]
python -m lifetxt tui [path ...]
python -m lifetxt fzf [path ...]
python -m lifetxt timer start path --id ID
python -m lifetxt timer pause
python -m lifetxt timer resume
python -m lifetxt timer stop
python -m lifetxt timer summary [path ...]
python -m lifetxt stats [path ...]
python -m lifetxt lifecycle-stats [path ...]
python -m lifetxt git-hook install
python -m lifetxt completion bash
python -m lifetxt serve [path ...]
python -m lifetxt web [path ...]
python -m lifetxt mcp [path ...]
python -m lifetxt config init
python -m lifetxt config show
python -m lifetxt init
python -m lifetxt doctor
python -m lifetxt quick "Title"
python -m lifetxt add "Title"
python -m lifetxt done [path ...]
python -m lifetxt complete [path ...]
python -m lifetxt assign [path ...]
python -m lifetxt batch [path ...]
python -m lifetxt archive [path ...]
python -m lifetxt undo [path ...]
python -m lifetxt summary [path ...]
python -m lifetxt inbox [path ...]
python -m lifetxt cleanup [path ...]
python -m lifetxt health [path ...]
python -m lifetxt review [path ...]
python -m lifetxt who [path ...]
python -m lifetxt search PATTERN [path ...]
python -m lifetxt find TERM [path ...]
python -m lifetxt snapshot [path ...]
python -m lifetxt lint [path ...]
python -m lifetxt diff FILE_A FILE_B
python -m lifetxt plot [path ...]
python -m lifetxt export-heatmap [path ...]
python -m lifetxt migrate [path ...]
python -m lifetxt from-markdown [path ...]
python -m lifetxt deps [path ...]
python -m lifetxt tag list [path ...]
python -m lifetxt watch [path ...] -- COMMAND
python -m lifetxt encrypt [path ...]
python -m lifetxt decrypt [path ...]
python -m lifetxt share [path ...]
python -m lifetxt digest [path ...]
python -m lifetxt template list
python -m lifetxt help
python -m lifetxt workspace list
python -m lifetxt project list
python -m lifetxt portfolio [path ...]
python -m lifetxt today [path ...]
python -m lifetxt area list [path ...]
python -m lifetxt backlinks ID [path ...]
python -m lifetxt temporal ID [path ...]
python -m lifetxt timeline ID [path ...] [--since ISO] [--until ISO] [--event TYPE] [--limit N] [--as-of TIMESTAMP] [--json]
python -m lifetxt timeline --workspace-timeline [path ...] [--since ISO] [--until ISO] [--event TYPE] [--project NAME] [--limit N] [--json]
python -m lifetxt history-check [path ...] [--id ID] [--commit-limit N] [--json]
python -m lifetxt freebusy [path ...] --from START --to END
python -m lifetxt flow [path ...] --date YYYY-MM-DD --day-start HH:MM --day-end HH:MM [--format text|json]
python -m lifetxt item-uri format ID [--base-url URL] [--json]
python -m lifetxt item-uri parse URI [--json]
python -m lifetxt backup verify BACKUP
python -m lifetxt backup verify --latest [--destination DIR]
python -m lifetxt query "QUERY" [path ...] [--explain]
python -m lifetxt view list
python -m lifetxt group list [path ...]
python -m lifetxt message recipients [path ...]
python -m lifetxt person list [path ...]
python -m lifetxt proposal list
python -m lifetxt ticket list [path ...]
python -m lifetxt version list [path ...]
python -m lifetxt sprint list [path ...]
python -m lifetxt rrule daily
python -m lifetxt update-check
python -m lifetxt update
python -m lifetxt server-init --server-config server-init.json
python -m lifetxt server-update --server-config server-update.json
python -m lifetxt remote profile-list
python -m lifetxt vm run program.life.txt --entry s1
```

| Command | 目的 |
|---|---|
| `check` | life.txt の構文と意味的な警告を検査 |
| `ids` | item ID の存在、欠落、重複を監査 |
| `links` | item 間の ID 参照を表示 |
| `sources` | 各 item を所有する入力ファイルを表示 |
| `convert` | 共有item modelを経由して入力・出力formatを明示的に変換 |
| `to-json` | life.txt を JSON 配列へ変換 |
| `to-jsonl` | life.txt を JSONL へ変換 |
| `to-csv` | life.txt を CSV へ変換 |
| `demo` | demo、test、screenshot 用の有効な life.txt record を生成 |
| `markdown` | safe Markdown field を HTML / text / JSON / JSONL として描画 |
| `import-ics` | iCalendar `.ics` の予定を life.txt event item に変換 |
| `import` | `import-ics` の ics/markdown/todoist/github preset を束ねる統一エントリポイント |
| `sync-ics` | iCalendar URL を取得して life.txt event item を再生成 |
| `filter` | item を絞り込み、life.txt / JSON / JSONL で出力 |
| `from-json` | JSON を life.txt へ変換 |
| `from-jsonl` | JSONL を life.txt へ変換 |
| `from-csv` | CSV を life.txt へ変換 |
| `status` | `person:` ごとの最新 `S` status / presence を表示 |
| `state` (`s`) | 直前の open な status を閉じて新しい presence status を記録 |
| `files` | `file:` / `dir:` attachment の確認・検証・hash 付与 |
| `start` | 作業開始: task を進行中に、timer 開始、presence を記録 |
| `stop` | 作業終了: timer 停止して `elapsed:` を記録、presence を閉じる |
| `notify` | type `M` の通知対象を表示、または常駐監視 |
| `agenda` | 日時範囲に関連する item を表示 |
| `assist` | 対話またはフラグで item を作成・更新 |
| `tui` | task、agenda、status を対話的な端末 workspace で操作 |
| `fzf` | `fzf` または `peco` で item を選択し action を実行 |
| `timer` | item の作業時間を計測し `elapsed:` に記録 |
| `stats` | task、habit、mood、project の統計を表示 |
| `git-hook` | life.txt 検査用 Git hook を導入または確認 |
| `completion` | shell completion script を生成 |
| `serve` | 任意機能の FastAPI REST API とブラウザGUIを起動 |
| `mcp` | AI client 向けの stdio MCP server を起動 |
| `config` | 外部 JSON config を作成または表示 |
| `init` | 対話形式の初回セットアップ。life.txt と .lifetxt.json を作成 |
| `doctor` | Python version、file、dependency、data の問題を検査 |
| `quick` (`q`) | 新規 item をすばやく作成して file に追記。title に `-` を渡すと stdin から読み込む |
| `done` (`d`) | task を完了にし `done:TODAY` を追記。habit (`H`) item では status を変えず、完了ログに `done:DATE` を追記する |（`--now` で時刻も記録）
| `complete` | repeat 付き task のインスタンスを完了し、次回インスタンスを生成。repeat が無ければ `done` と同じ動作 |
| `assign` | 既存 item の `assignee:` を変更 |
| `batch` | 複数の life.txt file に対して単純な操作を一括適用 |
| `archive` | 完了/中止済み item を別 file へ移動またはコピー |
| `undo` | 直前の書き込み操作前の状態に file を復元 |
| `summary` | life.txt file の概要を素早く表示 |
| `inbox` | project / due / assignee が未設定の open task を一覧表示 |
| `cleanup` | 問題を報告し、次に実行すべき command を提案するガイド付きナビゲーター |
| `health` | 停滞した task、未実施の habit、迫った deadline などの健全性チェック |
| `review` | 完了 task、habit、mood、elapsed time の期間サマリーを表示 |
| `who` | 各 person の最新 `S` item によるチーム presence サマリー |
| `search` | title や field 値の部分一致・正規表現・`--fuzzy`（typo 許容）で item を検索 |
| `find` | item、project、person、group、area、proposal を横断検索。`--fuzzy` 対応 |
| `snapshot` | life.txt file をタイムスタンプ付きで point-in-time backup |
| `lint` | key 名の typo、tag の大小文字、重複 key など style を検査 |
| `diff` | 2つの life.txt file の意味的な差分を表示 |
| `plot` | task/habit/mood/elapsed の統計を bar chart で表示 (text/SVG/PNG) |
| `export-heatmap` | task/habit の活動量を dependency-free SVG heatmap として出力 |
| `migrate` | life.txt file に in-place で format migration を適用 |
| `from-markdown` | Markdown task list (`- [ ] title`) を life.txt item に変換 |
| `deps` | `depends_on:`/`blocks:` の依存関係を tree 表示 |
| `tag` | tag 管理: list、rename、merge |
| `watch` | life.txt file の変更を監視し、変更のたびに command を再実行 |
| `encrypt` | passphrase で選択した field 値を in-place で暗号化 |
| `decrypt` | `enc:` 付き field 値を in-place で復号 |
| `share` | filter + review + chart をまとめた自己完結型 HTML/Markdown report を出力 |
| `digest` | `review` のサマリーを Slack、email、または local file へ送信 |
| `template` | 再利用可能な named item template を list / apply |
| `workspace` | 名前付き workspace とその source manifest を検査・検証する ([config.md](config.md#名前付きワークスペース) 参照) |
| `project` | `project:` record から構築した project を list / 検査 / 管理する ([projects.md](projects.md) 参照) |
| `portfolio` | project を state、進捗、risk、workload で比較する ([projects.md](projects.md) 参照) |
| `today` | 日次 command center: 現在の status、本日の event、overdue/due、next action、blocked、habit、inbox をまとめて表示。`--saved-view`/`--area` で絞り込み可能 ([life-hub.md](life-hub.md) 参照) |
| `area` | task と project を `area:` でグループ化する ([life-hub.md](life-hub.md) 参照) |
| `backlinks` | 指定 ID を参照している item (incoming link) を表示する ([life-hub.md](life-hub.md) 参照) |
| `temporal` | 1 item の派生 temporal context (overdue/due/staleness と近接する日付付き item) を表示する ([life-hub.md](life-hub.md) 参照) |
| `timeline` | Native 履歴をドメイン横断の時系列で表示する ([native-timeline.md](native-timeline.md) 参照) |
| `history-check` | Native 履歴と Git の意味的な変更を読み取り専用で照合する ([native-git-history-consistency.md](native-git-history-consistency.md) 参照) |
| `thread` | currentまたはGit-backed historical lifecycle thread、revision diff、派生 temporal context、consistency warningを表示する ([life-hub.md](life-hub.md) 参照) |
| `freebusy` | 期間内の `E`/`R` items について busy/free time interval と重複 conflict を表示する ([life-hub.md](life-hub.md) 参照) |
| `flow` | 読み取り専用の日次配置案、固定予定、未配置理由・診断とcanonical JSON（[Daily Flow Lite](#daily-flow-lite-flow)参照） |
| `item-uri` | ホスト非依存な `lifetxt://item/<id>` 論理 record link を format/parse する ([item-links.md](item-links.md) 参照) |
| `query` | 共通 query 言語で item を絞り込む ([query.md](query.md) 参照) |
| `view` | saved view (名前付き query) を list / 検査 / 実行する ([query.md](query.md) 参照) |
| `group` | messaging group を検査・検証する ([messaging.md](messaging.md) 参照) |
| `message` | message を作成し、宛先と配信状態を検査する ([messaging.md](messaging.md) 参照) |
| `person` | ある person の作業・message・meeting・membership の概要を表示する ([people.md](people.md) 参照) |
| `proposal` | Unified Inbox: staged proposal を review / edit / accept / reject する ([inbox.md](inbox.md) 参照) |
| `ticket` | development ticket (`record:ticket`): 新規作成、list、表示、編集、遷移、links ([§19](#19-最近追加されたコマンド範囲)、[tickets.md](tickets.md) 参照) |
| `version` | ticket release version を管理する ([tickets.md](tickets.md) 参照) |
| `sprint` | ticket sprint を管理する ([tickets.md](tickets.md) 参照) |
| `rrule` | recurrence rule を具体的な発生日へ展開する ([13.10](#1310-rrule-繰り返しルールの展開) 参照) |
| `update-check` | 新しい lifetxt release/tag が GitHub にあるか確認する、読み取り専用 ([16](#16-tourinitdoctor) 参照) |
| `update` | 実行中の lifetxt git install を新しい release/tag/ref へ fast-forward する ([16](#16-tourinitdoctor) 参照) |
| `server-init` | 本番運用向け Ubuntu Server bootstrap の plan-first コマンド ([§19](#19-最近追加されたコマンド範囲) 参照) |
| `server-update` | systemd 管理された install の guarded な本番更新コマンド ([§19](#19-最近追加されたコマンド範囲) 参照) |
| `server-report` | 稼働中の deployment に対する scheduled report job の plan/install/remove ([§19](#19-最近追加されたコマンド範囲) 参照) |
| `git-commit-worker` | opt-in の periodic Git-commit worker（既定で無効、[§19](#19-最近追加されたコマンド範囲) 参照） |
| `remote` | CLI から認証済み Remote Safe Mode を利用する: profile、読み取り、ticket 書き込み ([§19](#19-最近追加されたコマンド範囲) 参照) |
| `vm` | opt-in の Turing-complete VM: 有効な life.txt record を 2-counter machine として実行する ([vm.md](vm.md) 参照) |
| `context`、`memory`、`decisions` | Personal Context の決定論的な参照・修正コマンド ([personal-context-toolkit.md](personal-context-toolkit.md) 参照) |
| `context history`、`decision-review`、`change-feed` | 期間・上限付きの temporal review read コマンド ([temporal-review-reads.md](temporal-review-reads.md) 参照) |
| `future-intent` | 明示された未来時刻のみを返す bounded snapshot ([future-intent-snapshot.md](future-intent-snapshot.md) 参照) |

lifetxt にはこの file で詳しく説明していない小さな workflow / format-1.0
コマンド群もあります。[§19](#19-最近追加されたコマンド範囲) を参照して
ください。

### 1.1 コマンドカテゴリとガイド付きパス

上の表がフラットな完全リファレンスです。役割別の索引を見たい場合や、
まだコマンド名を知らない初心者は次を実行してください:

```sh
python -m lifetxt help
```

引数なしの `help` は "Start here" の最小ループ、下記のガイド付きパス
audience、そしてこの表と同じカテゴリ分類を表示します。
`python -m lifetxt --help` も、通常の flag reference の前にこのカテゴリ
分類を表示します。`help` の完全なコマンドリファレンス
（AI client 向けの `--json` 機械可読形式を含む）は [§16](#16-tourinitdoctor)
を参照してください。

| カテゴリ | コマンド |
|---|---|
| Getting Started / Daily | `tour`、`help`、`init`、`quick` (`add`)、`today`、`next`、`agenda`、`show`、`edit`、`done`、`complete`、`progress`、`clone`、`reopen`、`due`、`review`、`assist`、`state`、`start`、`stop`、`assign`、`timer`、`notify` |
| Query / Explore | `filter`、`search`、`find`、`query`、`view`、`summary`、`inbox`、`health`、`temporal`、`timeline`、`history-check`、`thread`、`lifecycle-stats`、`freebusy`、`flow`、`count`、`status`、`recent`、`item-uri`、`notes` |
| Projects / People / Collaboration | `project`、`procedure`、`portfolio`、`area`、`person`、`group`、`who`、`message`、`proposal`、`ticket`、`version`、`sprint` |
| Structure / Data Integrity | `check`、`integrity`、`maintenance`、`storage`、`ids`、`links`、`backlinks`、`sources`、`tag`、`lint`、`deps`、`diff`、`snapshot`、`undo`、`cleanup`、`files` |
| Import / Export / Reports | `convert`、`integration`、`import`、`export`、`import-ics`、`sync-ics`、`to-json`、`to-jsonl`、`to-csv`、`from-json`、`from-jsonl`、`from-csv`、`from-markdown`、`from-todo`、`to-ics`、`markdown`、`stats`、`plot`、`export-heatmap`、`standup`、`invoice`、`share`、`digest`、`report` |
| Interfaces / Integration | `tui`、`fzf`、`web`、`serve`、`mcp`、`ai`、`completion`、`git-hook`、`watch`、`remote` |
| Workspace / Configuration / Safety | `config`、`workspace`、`path`、`doctor`、`format`、`safety`、`capabilities`、`attachment`、`update`、`update-check`、`server-init`、`server-profile`、`server-update`、`server-report`、`git-commit-worker`、`backup` |
| Personal Context | `context`、`memory`、`decisions`、`decision-review`、`change-feed`、`future-intent` |
| Advanced / Experimental | `archive`、`batch`、`encrypt`、`decrypt`、`migrate`、`template`、`demo`、`vm`、`rrule` |

ガイド付きパス (`python -m lifetxt help AUDIENCE`):

| Audience | フロー |
|---|---|
| Beginner | `tour` -> `init` -> `add` -> `today` -> `done` |
| Daily user | `add` -> `today` -> `next` -> `show`/`edit` -> `review` |
| Power user | `query` -> `view` -> `project` -> `workspace` -> `links` |
| AI user | `mcp` -> `ai` -> `context` |
| Administration / development | `integrity` -> `safety` -> `format` -> `capabilities` |

1 コマンドを調べる (`python -m lifetxt help NAME`、`add` のような alias も
canonical なコマンドへ解決されます) と、カテゴリ、alias、read-only /
destructive の分類、コピー可能な例、related command が表示されます。
`--json` (または `--format json`) を付けると機械可読形式になります。この
category / audience / command のメタデータは `lifetxt/cli_taxonomy.py`
一箇所にまとまっているため、`--help`、`help`、この表が互いに drift する
と `tests/test_cli_taxonomy.py` が fail します。

### Daily Flow Lite (`flow`)

`flow` は明示的に利用する時間配置ビューです。`today`、`next`、`agenda`、
`freebusy` の置換・alias ではありません。[共有Liteコア](daily-flow-lite-contract.md)
の結果を表示するだけで、CLI独自の配置アルゴリズムはありません。
`do:`・予定・設定・ID・proposal・lock・undo・元ファイルは書き換えません。

```sh
lifetxt flow life.txt --date 2026-10-09 --day-start 09:00 --day-end 17:00
lifetxt flow life.txt meetings.life.txt --date 2026-10-09 --day-start 09:00 --day-end 17:00 --format json
lifetxt --workspace daily flow --date 2026-10-09 --day-start 09:00 --day-end 17:00
```

日付・開始・終了の3フラグは必須です。日付は厳密な `YYYY-MM-DD`、時刻は
`HH:MM`。終了は開始より後とし、終了の `00:00` のみ翌日午前0時の排他的境界です。
推測した勤務時間、`today` トークン、暗黙のタイムゾーン変換や他の日跨ぎはありません。
タイムゾーンは最初に解決された入力の `#! timezone:`、設定の `defaults.timezone`、
既存host policyの順です。具体的なIANA名またはUTCが必要で、未解決の `local`/
`host` は指定方法を案内して失敗します。解決したzone・offset付き時間帯・1回取得した
`evaluated_at` を表示し、対象が当日なら経過済み時間には配置しません。

明示pathが設定より優先されます。省略時は既存workspace/configの入力を使い、
workspaceの `archive` roleを除外します。fallbackは `life.txt` で、stdinではありません。
`-` ならstdinを1回読み取ります。既存directory/glob展開を使い、明示選択した全ファイルを
activeとして扱うため、archiveは選択directory/glob外に置いてください。
archiveの自動発見・importや全ファイルシステム検索はありません。realpathのaliasは重複排除し、
読み取ったactive全ファイルを予定・依存関係の判定に使います。候補filterで会議を隠しません。

テキストは `[fixed]`、`[candidate]`、`[policy_break]`、`[buffer]`、瞬間マーカー、
certifiedな残り空き時間を区別します。未配置のprimary/secondary理由、構造化 `why`、
診断、inventory/completeness、source token・行・ID・revisionを表示し、制御文字はescapeします。
初期CLIにpolicy overrideはなく、休憩・bufferはコア既定の0です。Taskには安定した `id:` と
単一の正の `est:` が必要です。`elapsed:` から残り時間を推測せず見積全体を使用し、
容量不足は `insufficient_capacity` として返します。短いTaskを捏造しません。

`--format json` はcanonical `daily-flow-lite-v1` オブジェクトをstdoutへ直接出力し、
モデルのフィールドと行順を維持します。parserメッセージ・失敗案内はstderrです。
入力・実効設定・zone・基準時刻が同じならJSONも同じですが、通常実行ごとに
`evaluated_at` は変わります。ファイルrevisionは既存snapshotの正確なbyte SHA-256
（BOM/CRLF含む）です。stdinは `parsed_snapshot` と明示したfallbackを使います。
コアは解析itemを含むsourceのみrevision一覧に載せ、空ファイルは載せません。

モデル構築後に選択path集合とfile hashを再確認します。変更があれば同じ基準時刻で
1回だけ再試行し、再度変われば汎用のblocked `source_changed` を返します。
読み取り時の検査でありlockでも出力後の変更に対する保証でもありません。
設定は今回読み込んだ実効in-memory snapshotで、live watchではありません。
不足・読み取り不能sourceや不正CLI入力は計画を出さず失敗します。
入力上限は1ファイル16 MB、選択全体400万decoded文字と、共有コアのitem/edge/展開上限です。
busyデータを黙って切り捨てません。

終了コードはcompleteモデルが `0`（通常の容量不足も含む）、partial/blockedや入力失敗が
`1`、argparse用法エラーが `2` です。partialは安全な候補を残す場合がありますが、
見積不足・不正見積・inventory上限を明示します。blockedは不確実性を表示して候補を出しません。
繰り返し、不完全・曖昧な占有、DST切替日、過去日、対象に関係する2日超の予定span
（UTCでも）は未対応です。診断を修正し入力を絞る・再読み込みしてください。
不明な占有を空きとして扱わないでください。

### 1.2 多言語化 (Localization)

lifetxt の人間向け CLI 出力（見出し・案内文・`help`）は英語または日本語で
表示できる。コマンド名・option 名・Format 1.0 の構文、そしてあらゆる
machine-readable 出力（`--json`/`--format json`/JSONL/CSV、Web API、MCP、
schema）は locale によって変化しない。変化するのは表示文字列のみである。

```sh
lifetxt --lang ja help beginner
LIFETXT_LANG=ja lifetxt today
lifetxt --lang en today
```

locale は次の優先順位で解決される: 明示的な `--lang` 値、`LIFETXT_LANG`
環境変数、OS/プロセスの locale、最後に English。日本語の OS locale は
よくある表記（`ja`、`ja_JP`、`ja-JP`、`ja_JP.UTF-8`）のいずれでも `ja` に
正規化される。未対応の locale は失敗せず English へ fallback する。ある
文字列に日本語訳が無い場合も、crash や空表示にはならず English へ
fallback する。

```sh
lifetxt --lang ja help
lifetxt --lang fr help    # 未対応の locale: English へ fallback
```

Beginner/Daily の流れ（`tour`、`init`、`add`/`quick`、`today`、`done`/`complete`）
と、`check`/`lint`/`doctor` の代表的な固定ラベル・次の一歩の案内が対象。
parser/validator が生成する個々の diagnostic メッセージはまだ翻訳対象外で、
その raw text・code・severity・location は English のままであり `--lang` の
影響を受けない。

### 1.3 あいまい検索 (Fuzzy Search)

`search` と `find` は既定で完全な部分一致のみを対象とする。`--fuzzy` を付けると、
pattern から一定の編集距離（typo や打ち間違い）以内の field も対象になる。あいまい
検索は opt-in であり、比較前に Unicode 正規化を行うため（全角・半角の日本語や
Latin 文字の大小文字差は無視される）、完全一致は常に近似一致より上位に表示され
る。`search --regex` と `--fuzzy` は併用できない。正規表現には類似度スコアという
概念がないため。

```sh
python -m lifetxt search "stast" --fuzzy life.txt   # "stats" を含む title にも一致
python -m lifetxt find "stast" life.txt --fuzzy      # item / project / person / group / area / proposal 全体で同様の許容
```

### 1.4 安全に確定できる `lint --fix`

`lint` は既定で read-only。`--fix` は、単一の deterministic かつ意味を変えない
置換で解決できる finding だけを自動修正する -- 既知の key typo (`L001`) と
非標準の casing (`L002`) のみ。それ以外の finding（duplicate key や custom
`--ruleset` match）は変更しない。`--fix` は曖昧な置換を推測しない。

```sh
python -m lifetxt lint life.txt --fix              # 安全な修正を適用
python -m lifetxt lint life.txt --fix --dry-run    # 書き込まずにpreview
```

`--fix` は書き込み前に、そのファイルの完全な修正 plan を構築し、結果全文を
canonical parser で再検証する。1つでも修正後に parse error を起こす場合、
そのファイルの修正は（ファイル名を表示して）まとめてskipされ、部分適用は
行わない -- 修正は常に「1つの完全な、再検証済みファイル」としてのみ書き込まれる。

## 2. 共通仕様

### 2.0 外部 config

任意のコマンドで、subcommand の前に `--config FILE` を指定できます。省略時は
`LIFETXT_CONFIG`、`.lifetxt.json`、`lifetxt.config.json` の順で探索します。

```sh
python -m lifetxt config init -o .lifetxt.json
python -m lifetxt --config .lifetxt.json check
python -m lifetxt agenda --config .lifetxt.json --around now --window 1d
```

`paths` は life.txt 読み込み系 command の default input files、`write_file` は
`serve` の writable file、`message` は type `M` の作成 default、`sync_ics` は
calendar sync の default source / output を指定します。

### 2.1 入力 path

ファイルを読むコマンドでは、`path ...` は省略可能で、複数指定できます。
複数入力は指定順に読み込まれます。
`*.life.txt` や `projects/**/*.life.txt` のような glob も指定できます。
ディレクトリを指定した場合は、その直下の life.txt 風 `.txt` ファイルを読み込みます。

複数ファイルの展開は決定論的です。明示的に指定した path は呼び出し順を保持し、
glob に一致した path は path 順にソートされ、ディレクトリに一致した path は
`life.txt`、`*.life.txt`、`*_life.txt`、`*.txt` という固定の pattern 優先順位を
使用し、各 pattern 内では名前順にソートされます。重複する path は絶対 path の
同一性で除去されます。

```sh
python -m lifetxt check life.txt
python -m lifetxt check work.life.txt home.life.txt
python -m lifetxt check "projects/**/*.life.txt"
python -m lifetxt check examples
python -m lifetxt check -
type life.txt | python -m lifetxt check
```

path を省略するか `-` を指定した場合、標準入力から読み込みます。
ファイル入力の場合、診断には line / column の前に source path が付きます。
stdin のみの場合は source path を省略します。

1 つのコマンドで読み込んだすべての file は、ID check と参照検査において
1 つの論理集合として扱われます。`parent:`、`ref:`、`depends_on:`、`blocks:`、
`related:`、`duplicate_of:`、`replaced_by:` は読み込んだどの file の ID も
参照できます。`check`、`links`、`ids`、`to-json`、`to-jsonl` などのコマンドは
同じ入力集合を使うため、file をまたぐ参照を解決したい場合は関連する file を
すべて渡すか、共有 path を設定してください。参照 cycle 検出
（`parent:`、`depends_on:`/`blocks:`、`duplicate_of:`、`replaced_by:`）も
読み込んだすべての file にまたがり、cycle が始まった file だけには限定され
ません。

複数の入力 source の中に存在しない file や権限のない file がある場合、
出力が行われる前に操作全体が明示的に失敗します。エラーには失敗した path が
（元になった OS エラーを通じて）含まれ、コマンドは非ゼロで終了します。残りの
読み取り可能な source が部分的に読み込まれたり報告されたりすることはありませ
ん。これはコマンドごとではなく、`lifetxt` の最上位の entry point で一律に
強制されます。symlink の入力 file は黙ってスキップされるのではなく、通常の
file と同様に読み込まれます。path の重複除去は symlink を解決せず絶対 path
を比較するため、symlink とその参照先の実 file が両方渡された場合は 2 つの
別々の source として扱われ、黙って統合されるのではなく正しく重複 ID の
warning が発生します。

### 2.2 出力 path

`-o` / `--output` を持つコマンドでは、指定したファイルに出力します。
指定しない場合は標準出力へ出力します。

`assist` の作成モードでは、`--output FILE` は生成した 1 行を `FILE` に追記します。
ファイル全体を上書きしません。`assist --update` では、`--output FILE` は更新後の
ファイル全体を `FILE` に書き込みます。

### 2.3 出力形式

| Format | 意味 |
|---|---|
| `text` | 人間向けの表または診断 |
| `life` | life.txt 行 |
| `json` | JSON 配列 |
| `jsonl` | 1 行 1 JSON object |

### 2.4 入れ子 item

インデントされた item 行は、階層化 record として parse されます。子 item に
`parent:` がない場合、nearest less-indented ancestor の ID key、通常は `id:`、
から `parent:` を推論します。

```txt
[ ] T Research_Project id:proj_research
  [ ] T Literature_Review id:task_lit
    [N] N Reading_Memo
```

JSON / JSONL では、インデントされた item に `indent` field が含まれます。
life output は既定で元の行を保持します。`--canonical` を使うと、推論された
`parent:` が detail として展開される場合があります。

階層の canonical form は明示的な `parent:` です。`--canonical` は indentation を除去し、推論できる場合は `parent:` を保持または追加します。

### 2.5 終了コード

| Code | 意味 |
|---|---|
| `0` | 成功 |
| `1` | 検証エラーまたはコマンドエラー |
| `2` | サブコマンド不足などの CLI usage error |

### 2.5.1 CLI エラーからの復帰

CLI level のエラー（life.txt の内容そのものに関する `check` diagnostic
とは別。[§3](#3-check) 参照）は、これまで通り元の1行の `ERROR: ...`
message を stderr にそのまま表示し、終了コードも変わりません -- script や
redirect された出力は byte-for-byte 同じ挙動のままです。stderr が実際の
対話端末である場合に限り、よくある回復しやすい5つの error family に
追加の actionable な guidance が、その行の後に付きます:

| Family | 追加される guidance |
|---|---|
| 未知の command（`todya` のような typo） | `lifetxt help` と同じ runtime-derived registry から、最も近い実在の command 名の `Did you mean?`（架空の command は出しません）と `lifetxt help beginner` |
| global option（`--config`、`--workspace`、`--lang`）の値が不足 | 正確な `Usage: --OPTION VALUE_KIND` の形式 |
| 未知の workspace 名 | 実際に設定されている workspace 名に対する `Did you mean?` と、`Available:` の全一覧 |
| 設定ファイルが欠落・不正（invalid JSON、JSON object でない） | 次の一歩としての `lifetxt doctor` |
| 入力 path が欠落・読み取り不可 | 読み取れなかった path をそのまま示し、lifetxt が実際に使う path を確認する `lifetxt path` |

候補は常に実在する（command・workspace・alias の）名前のみです -- 近い
候補がない場合は `Did you mean?` 行自体を出さず、推測はしません。これは
終了コードを一切変更せず、`--format json`/`--format jsonl` などの
構造化出力には何も追加しません。

### 2.6 フォーマット互換性

CLI は [life_txt_format_spec.md](./life_txt_format_spec.md) のファイル文法に従います。互換性で重要な点は次の通りです。

- life.txt ファイル内の detail は `key:value` のみです。
- `key=value` は `assist -d`、`assist --add-detail`、対話 detail prompt などの helper 入力だけで使える便宜記法です。
- JSON / JSONL では、detail は値が 1 つでも常に配列です。
- CSV 変換では `status`、`type`、`title` 列が必須です。それ以外の非空列は detail になり、JSON 配列セルは同じ key の複数値になります。
- `filter`、`agenda`、`stats`、`to-json`、`to-jsonl`、`to-csv`、`markdown` は status、type、project、tag、user、team、detail、text、time filter の実装を共有します。
- `check`、`ids`、`links`、各 converter は同じ parser を使うため、ある読み込み command が受け付ける構文は他の読み込み command でも受け付けます。
- 複数入力ファイルは ID 重複と参照検査では 1 つの論理集合として扱われます。

command 対応表:

| Command | life.txt 読み込み | life.txt 書き込み | 構文検証 | item filter |
|---|---:|---:|---:|---:|
| `check` | yes | no | yes | no |
| `ids` | yes | `--assign` 時のみ | yes | no |
| `links` | yes | no | yes | relation filter |
| `to-json`, `to-jsonl`, `to-csv`, `markdown` | yes | no | yes | yes |
| `from-json`, `from-jsonl`, `from-csv` | no | yes | serializer rule | no |
| `demo` | no | optional | generated item validation | type selection only |
| `filter` | yes | yes | yes | yes |
| `status` | yes | no | yes | `--person`, `--active` |
| `notify` | yes | no | yes | notification 固有 |
| `agenda` | yes | `--format life -o` 時のみ | yes | yes |
| `assist` | update 時は yes | yes | `--no-check` 以外 yes | no |
| `import-ics`, `sync-ics` | `.ics` | yes | generated item validation | no |
| `tui` | yes | no | yes | dashboard 固有 |
| `fzf` | yes | `done` と `delete` action | yes | yes |
| `timer` | yes | `start` と `stop` が 1 item を更新 | yes | summary filter |
| `stats` | yes | no | yes | yes |
| `git-hook` | no | Git hook のみ | no | no |
| `completion` | no | 任意の script output | no | no |
| `serve` | yes | API/UI 経由で yes | yes | URL/API filter |

### 2.x format compatibility note

life.txt の detail は file 内では `key:value` です。`key=value` は `assist`
などの helper input でのみ受け付けます。行末の `\` は次の物理行と結合され、
`check`、`filter`、`agenda`、converter などすべての読み取り系 command で
同じ logical-line parser により扱われます。

### 2.y Cross-file input set

1 回の command で読み込まれたファイル群は、ID check と reference 解決では 1 つの logical input set として扱われます。`parent:`、`ref:`、`depends_on:`、`blocks:`、`related:`、`duplicate_of:`、`replaced_by:` は、同時に読み込まれた任意のファイル内の ID を参照できます。cross-file reference を解決したい場合は、関連ファイルをすべて path / glob / config paths で渡してください。

## 2.7 省略記法

よく使う操作には短い書き方があります。CLI、TUI、Web UI で共有されているため、
同じ記法はどこでも同じ意味になります。

### キャプチャ記号

Quick (`quick` / `q` / `add`) は完全なlife.txt 1行も受理します。例：
`lifetxt quick '[N] N "Idea" body:"text"' --append life.txt`。
ローカル／Remote TUI・Web・MCPのQuick入口も同じ共通resolverを利用します。


`quick`、TUI の `/add`、Web のクイック追加欄は、タイトル中の 4 つの記号を展開します。

優先順位、繰返し、quote、literal sigil、validation、保存結果、surface差異を含む
正規referenceは[Quick capture と省略記法](./quick-capture.md)です。以下の短い表は
command referenceとして残しています。

| 記号 | 展開結果 | 例 |
| --- | --- | --- |
| `@NAME` | `project:NAME` | `@home` |
| `#NAME` | `tag:NAME` | `#errand` |
| `!VALUE` | `priority:VALUE` | `!high` |
| `^DATE` | `due:DATE` | `^tomorrow` |

```sh
lifetxt q "Buy milk @home #errand !high ^tomorrow"
# [ ] T "Buy milk" project:home tag:errand priority:high due:2026-07-20 id:task_...
```

空白で区切られた単語全体のみが対象なので、`Mail a@b.com about it` はアドレスを保持し、
`Compute 10 ^ 2` はキャレットを保持します。
`\@literal` のように backslash を前置すればそのまま残り、`--no-shorthand` で
そのキャプチャだけ展開を無効にできます。
`#tag` は複数指定すると累積し、単一値の key は `--project` などの明示的な flag が優先されます。

記号だけのタイトルはタイトルなしの record を作らずに拒否され、
未知の `^date` は解釈不能な値を書き込まずに明示的に失敗します。

### todo.txt形式を明示した追加

todo.txt記法で書いた1件のtaskを追加するときは`--syntax todo`を指定します：

```sh
lifetxt add --syntax todo \
  "(A) 2026-10-26 Prepare proposal +Work @office due:2026-10-30"
```

これは明示モードであり、通常のQuick入力をtodo.txtとして自動判定しません。
共有todo decoderがpriority、作成日・完了日、project、context、Unicode token、
有効な`key:value`拡張を変換した後、既存のvalidation、ID、重複検査、lock、
atomic writeを使用します。受理するのは物理1行だけです。ファイルや複数taskは
`convert --from todo --to life`を使用してください。todo modeでは`--project`、
`--type`、`--preset`、各detail flagなどの意味上書きを併用できないため、値は
todo.txt task内に記述します。不正な日付や複数行は出力先を変更する前に失敗します。

### 名前付き capture preset

`--preset NAME` は、設定した `capture.presets.<name>` オブジェクトの
`type`/`status`/`project`/`tags`/`priority` の既定値を、shorthand と
明示的な flag が実行される前に適用します。そのため、同じ field については
shorthand と明示的な flag のどちらも preset より優先されます：

```sh
lifetxt quick --preset work-task "Prepare proposal"
lifetxt quick --preset work-task "Fix bug !high"    # 明示的な !high が preset の priority を上書き
lifetxt add --preset idea "Try local-first sync"    # add/q も同じ --preset を共有
```

設定契約、優先順位、tag の merge 挙動は
[config.md](config.md#名前付き-capture-preset) を参照してください。

### 相対日付トークン

日付を受け取るすべての箇所（`--due`、`--do`、`--until`、`^` 記号、TUI の `/due`）で
以下のトークンが ISO 日付に解決されます。

| トークン | 意味 |
| --- | --- |
| `today` / `tomorrow` / `yesterday` | そのままの暦日 |
| `monday` 〜 `sunday` | 次に来るその曜日 |
| `next_monday` 〜 `next_sunday` | 翌週のその曜日 |
| `next_week` | 次の月曜日 |
| `+3d` `-1w` `+2m` `+1y` | 日・週・月・年単位の符号付きオフセット |

月単位のオフセットは有効な日に丸められるため、1 月 31 日の `+1m` は 2 月 28 日になります。
トークンは閉じた集合です。安全な箇所では未知の値をそのまま通し、
実際の日付が必要な箇所では拒否します。

### コマンドの短縮名

| 短縮名 | コマンド |
| --- | --- |
| `add` | `quick` |
| `q` | `quick` |
| `d` | `done` |
| `s` | `state` |
| `a` | `agenda` |
| `f` | `filter` |

`add` は初心者向けの綴りです。`lifetxt add "Buy milk ^tomorrow"` は
`lifetxt quick "Buy milk ^tomorrow"` と完全に同じ動作をします
（同じパーサー、同じハンドラー、同じ書き込み経路）。
既存のワークフローやスクリプト向けに `quick`/`q` も引き続き使用できます。

TUI の command palette にも 1 文字の別名があります: `/d` `/s` `/a` `/f` `/t` `/e`
`/u` `/n` `/q`。別名の完全一致は fuzzy 順位より優先されるため、
`/d` は必ず `/done` であり `/detail` や `/delete` にはなりません。

---

## 2.8 プレゼンス status

`status` は現在の状態を読み、`state`（別名 `s`）が書き込みます。

```sh
lifetxt s busy                          # 直前の status を閉じて新しい status を開く
lifetxt state focus --title "Deep Work" # タイトルを明示
lifetxt state busy --note "in the lab" --project research
lifetxt state --end                     # 現在の status を閉じる
lifetxt status                          # 現在の status を読む
```

1 回の遷移で 2 つの編集を行います。その人の open な `S` record に `to:` と `[x]` を付け、
`from:` を持つ新しい `[/]` record を追記します。
手作業だとこの「閉じる」を忘れ、現在有効に見える record が 2 つ残ります。

すでに開いている状態と同じ状態に切り替えた場合は何も書き込まずにその旨を表示します。
`lifetxt s busy` を繰り返すと長い busy の区間が切れ端と新 record に分割され、
本当の開始時刻が失われるためです。新しい record を作りたい場合は `--force` を渡します。
`--at YYYY-MM-DDTHH:MM` で過去日時の遷移、`--person` で他人の status を扱えます。
同じ人物の open な record が既に 2 つある場合は、3 つ目を足さずに両方を閉じます。

---

## 2.9 完了時刻

`done` は task を閉じるときに `done:` を追記します。精度は設定できます。

```sh
lifetxt done life.txt t1              # done:2026-07-19
lifetxt done life.txt t1 --now        # done:2026-07-19T14:32
lifetxt done life.txt t1 --date-only  # config が datetime でも日付のみを強制
```

```json
{ "done": { "precision": "datetime" } }
```

`precision` は `date`（既定）または `datetime` を受け付け、それ以外は明示的に失敗します。
flag は config より優先されます。
habit（`H`）の完了ログはどの設定でも日付のみです。ログは 1 暦日 1 件であり、
時刻を入れると同日重複の検出が壊れるためです。

format 仕様では `done:` は元から日付または日時を許容しているため、
この設定を変えても file format は変わりません。

---

## 2.10 start と stop

`start` と `stop` は作業セッションの前後に必要な 3 つの編集をまとめます。

```sh
lifetxt start life.txt t1     # task を [/] に、timer 開始、presence を busy に
lifetxt stop                  # timer 停止して elapsed: を書き、presence を閉じる
lifetxt stop --done           # さらに task を完了して done: を書く
```

`start` は `--state` で `busy` 以外を指定でき、`--no-timer` / `--no-presence` で
どちらかを省略できます。`stop` は実行中の timer から file と item を読むため引数不要です。
どちらも `--dry-run` に対応します。

timer は `lifetxt timer` と共有され同時に 1 つだけなので、
`start` は 2 つ目の開始を拒否し、実行中の task 名を表示します。

---

## 2.11 外部ファイルとディレクトリ

`file:` と `dir:` は item をディスク上の対象と関連付けます。
path は forward slash で保存され、shell の作業ディレクトリではなく
**life.txt file** を基準に解決されるため、どこから実行しても同じ結果になります。

```sh
lifetxt files life.txt                 # 全 attachment と状態を一覧
lifetxt files life.txt --update        # #sha256= hash を記録・更新
lifetxt files life.txt --check         # 欠落や変更があれば exit 1
lifetxt files life.txt --problems      # 対応が必要なものだけ表示
lifetxt files life.txt --format json   # 機械可読出力
```

| status | 意味 |
| --- | --- |
| `ok` | 存在し、記録された hash と一致 |
| `unhashed` | 存在するが hash 未記録 |
| `changed` | 存在するが内容が hash と異なる |
| `missing` | その path に何もない |
| `wrong_type` | `file:` がディレクトリ、または `dir:` が file を指している |
| `error` | 値を解析・読み取りできない |

`--update` は同時に path を正規化するため、Windows 形式の `.\docs\spec.md` は
`./docs/spec.md` になります。
存在しない対象には誤解を招く hash を付けず、path のみを残します。

`check` は attachment の診断を含みます。
存在確認と移植性の検査は軽いため既定で行い、
hash 検証は参照先 file を読みディレクトリを走査するため任意です。

```sh
lifetxt check life.txt                  # W401 欠落、W403 種別違い、W404 移植性
lifetxt check life.txt --verify-files   # W402 内容変更を追加
lifetxt check life.txt --no-files       # attachment の検査を省略
lifetxt check life.txt --category files # attachment の診断のみ
```

ディレクトリの hash は version control や build のディレクトリを除外します。
設定は次のとおりです。

```json
{
  "attachments": {
    "ignore": [".git", "node_modules", "__pycache__"],
    "max_files": 2000,
    "max_bytes": 209715200
  }
}
```

上限は `dir:` が巨大な場所を指したときに、固まらず明示的に失敗するためのものです。

---

## 3. `check`

life.txt の構文と意味的なルールを検査します。

```sh
python -m lifetxt check [path ...] [--format text|json|sarif] [--warnings-as-errors]
python -m lifetxt check life.txt --severity warning --category reference
python -m lifetxt check life.txt --code E010,W213 --format json
python -m lifetxt check life.txt --format sarif > lifetxt.sarif
```

| Option | 意味 |
|---|---|
| `path ...` | 入力ファイル。`-` なら標準入力 |
| `--format text` | 人間向けの診断を表示 |
| `--format json` | 診断を JSON で表示 |
| `--format sarif` | 診断を SARIF 2.1.0 document として表示（下記参照） |
| `--warnings-as-errors` | warning がある場合も非ゼロ終了 |
| `--severity error|warning` | severity で絞り込み。複数回指定または comma-separated |
| `--code CODE` | `E010` や `W213` などの診断 code で絞り込み。複数回指定または comma-separated |
| `--category CATEGORY` | 診断 category で絞り込み。複数回指定または comma-separated |

診断 filter は出力と終了コードの両方に適用されます。たとえば
`--category reference` は reference category に一致した診断だけで終了コードを決め、
無関係な syntax や style の診断は対象外にします。

Category:

| Category | 主な診断 |
|---|---|
| `syntax` | status、type、title、detail syntax などの parser error |
| `schema` | core status/type value の不正 |
| `style` | key style と custom-key recommendation |
| `time` | date/time value format と range warning |
| `status` | presence/status item rule |
| `message` | message item sender/recipient/notification rule |
| `id` | duplicate ID と unsafe ID-like value |
| `reference` | missing/self/cyclic/ambiguous reference |
| `recurrence` | `repeat:`、`RRULE:`、`interval:`、`count:` recommendation |
| `duration` | `est:` や `elapsed:` などの duration field |
| `workflow` | status/detail workflow と dependency-state recommendation |
| `files` | attachment target、type、content-hash、portability diagnostic |
| `semantic` | 上記に含まれない semantic diagnostic |

JSON diagnostics:

`check --format json` は diagnostic object の配列を返します。安定 field は
`severity`、`code`、`category`、`message`、`source`、`line`、`column`、
`hint` です。`category` は公開 contract の一部で、`--category` が受け付ける
category と一致します。`hint` は常に string として存在し、補足がない diagnostic
では `""` を使います。parser/validator diagnostic は、安全な一般的修正案が
ある場合に非空の `hint` を返します。この release では、意図的に空のまま残す
parser/validator diagnostic code はありません。その他の diagnostic producer は、
安全な案内がない場合だけ `""` を返すことがあります。

`source`、`line`、`column` は、その location component が分からない場合は
省略されます。consumer は未知 field を無視してください。これにより、将来の
release で field を追加しても script を壊さず拡張できます。今回の transition は
additive です。以前の CLI JSON output を読む script は、既存 field をそのまま
読み続けられますが、exact-key validation は `hint` と将来の未知 field を許容する
ように緩めてください。既存の安定 field を削除または rename する場合は、先に
transition period を文書化します。その期間は古い field 名も利用可能で、削除は
後続 release でだけ行います。`span` は parser-native end span が実装されるまで
意図的に deferred です。`line` と `column` から安定した `span` を推測しないでください。

raw-line validation surface である `POST /api/check-line` と MCP `check_line`
も同じ diagnostic object shape を使います。

Text diagnostics:

`check` の default text output は、各 diagnostic を小さな block として
表示します: header 行（`path:line:column  SEVERITY CODE  message`）、
`^` caret 付きの source-line snippet（diagnostic 自身の end position が
同じ行内で分かっている場合は `^~~~` の range）、そして `hint` がある場合は
その text です。source snippet は、diagnostic の file が元の path・行番号で
まだ読める場合にのみ表示されます -- 読めない、あるいは既に変更された source
は失敗せず header 行だけの表示に fallback します。末尾には filter 後の
diagnostic 全体を要約する `N problems: X error(s), Y warning(s)` 行が
付きます。これは上記の安定 JSON field に対する presentation-only の拡張で
あり、`--format json` には一切影響しません。

明示的に対応している少数の diagnostic（invalid な status/type token、
known または type-recommended な key に近い detail key、invalid な
`state:` 値）については、text output が diagnostic 自身の hint の直後に
`Did you mean?` 行（候補が複数同程度に妥当な場合は bullet list）を追加する
ことがあります。これはあくまで提案であり、parser/validator が受理する内容を
一切変えず、file を mutation せず、diagnostic の severity・code や command
の exit code も変えません。候補は lifetxt の既存 canonical vocabulary
（status/type token とその known alias、known/recommended な detail-key
set、known な `state:` 値）からのみ取得します。canonical vocabulary に近い
候補がない key はそのまま custom data として扱われ、無理に候補を出すことは
ありません。`--format json` に suggestion field が含まれることはありません。

text output はさらに、1つの狭く根拠のある root-cause / secondary 関係を
表示します: 全く同じ source line 上で繰り返される `E009`/`E010`
（「detail に見えない」）失敗です。この2つの code は、parser の
1行あたり1回の detail-parsing loop 呼び出しからしか生成され得ません
（例えば quote されていない複数語の title は、残りの単語がその loop に
渡り、それぞれ別々に報告される失敗になります）。その行で最初に出た
diagnostic には `Related: N other diagnostic(s) on this line may be
consequences of this one` という note が、それ以降の diagnostic には
`Related: possibly caused by CODE at column N above; fix that first` と
いう note が付きます。これは意図的に狭い範囲に限定されています:
単に同じ行・近い行にある、code が似ている、message が似ているだけの
diagnostic 同士がこの方法で関連付けられることはなく、この特定の、
構造的に保証された code の組み合わせのみが対象です。`--code`/
`--severity`/`--category`/`--ignore` による filter は先に適用され、
関係は残った diagnostic に対して再計算されます: 相手がすべて filter
で除外されれば、残った diagnostic には relation note が付かず、逆に
最初の diagnostic だけが除外されても、残りの diagnostic 同士は自分たち
だけで group を形成します。`--format json` にもこの関係が含まれることは
ありません。

SARIF 出力:

`--format sarif` は、`text`/`json` が表示するのと全く同じ filter 済み
diagnostic から [SARIF 2.1.0](https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html)
document を生成します -- `--code`/`--severity`/`--category`/`--ignore`/
`--warnings-as-errors` はすべて同じように適用され、result の件数と順序は
常に `--format json` の diagnostic 配列と一致します。これは純粋に
read-only な export です: validation を再実行・変更することはなく、
network・upload・credential の扱いは一切ありません -- 出力を file へ
pipe して、SARIF を受け取る側（例えば GitHub Code Scanning の
`upload-sarif` Action や IDE extension）にその file を渡してください:

```sh
python -m lifetxt check life.txt --format sarif > lifetxt.sarif
```

Mapping: `code` は `ruleId` になります（同じ code は occurrence ごとに
繰り返されず、1つの deduplicated rule entry になります）。`severity` は
`level`（`error`/`warning`。lifetxt の2つの severity にそのまま対応）に
なります。`source` は `artifactLocation.uri` になります（絶対 path は
Windows/POSIX いずれでも `file://` URI に、相対 path -- 一般的なケース
-- はそのまま使われます。これは SARIF の relative-URI-reference 形式が
直接許容するものです）。`line`/`column` はオフセット変換なしで
`region.startLine`/`startColumn` になります。SARIF の column 意味論は
lifetxt 自身の1始まりの規則と既に一致するためです。`end_line`/
`end_column` は、diagnostic が既に正確な end position を持つ場合にのみ
`region.endLine`/`endColumn` になります -- 不明な end を推測することは
ありません。`hint` は、空でない場合 `result.properties.hint` として
運ばれます。`text`/`json` 出力はこの追加によって一切変わりません。

例:

```sh
python -m lifetxt check life.txt
python -m lifetxt check life.txt --warnings-as-errors
python -m lifetxt check life.txt --format json
python -m lifetxt check life.txt --format sarif > lifetxt.sarif
python -m lifetxt check life.txt --category id,reference
```

### 3.1 `ids`

item ID を監査します。既定ではファイルを変更しません。`--assign` を指定した場合だけ、ID がない item に ID を追加できます。

```sh
python -m lifetxt ids [path ...] [--only all|present|missing|duplicates]
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt。`-` なら標準入力 |
| `--key KEY` | 監査する detail key。省略時は config の `ids.key`、`api.id_key`、または `id` |
| `--only all` | summary、duplicate IDs、missing IDs を表示 |
| `--only present` | 存在する ID 一覧を表示 |
| `--only missing` | ID がない item だけ表示 |
| `--only duplicates` | 重複 ID だけ表示 |
| `--format text|json|jsonl` | 出力形式 |
| `--pretty` | JSON を整形して出力 |
| `--assign` | ID がない item へ ID を付与 |
| `--dry-run` | ファイルを書き換えず予定だけ表示 |
| `--backup` | `--assign` で変更前に `FILE.bak` を作成 |
| `--prefix PREFIX` | `--assign` で使う ID prefix。省略時は type 別 config prefix |

例:

```sh
python -m lifetxt ids life.txt
python -m lifetxt ids life.txt archive.life.txt --only duplicates
python -m lifetxt ids life.txt --only missing --format json --pretty
python -m lifetxt ids life.txt --assign --dry-run
python -m lifetxt ids life.txt --assign --backup
python -m lifetxt ids "projects/**/*.life.txt" --assign --prefix item --dry-run
```

### 3.2 `links`

`parent:`、`ref:`、`depends_on:`、`blocks:`、`related:`、`duplicate_of:`、`replaced_by:`、`follows:`、`realizes:` など、item ID を指す関係を表示します。

```sh
python -m lifetxt links [path ...]
python -m lifetxt links life.txt --id task_report --direction incoming
python -m lifetxt links life.txt --id task_report --direction outgoing --format json --pretty
python -m lifetxt links life.txt --relation depends_on --relation blocks
python -m lifetxt links life.txt --chain task_report
python -m lifetxt links life.txt --chain task_report --format json --pretty
python -m lifetxt links life.txt --topo
python -m lifetxt links life.txt --critical-path
python -m lifetxt links life.txt --critical-path --chain task_report
python -m lifetxt links life.txt --path task_a task_b
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt。`-` なら標準入力 |
| `--id ID` | この ID に接続する link だけ表示 |
| `--chain ID` | この ID の dependency blocker chain を表示。`--critical-path` の root としても使える |
| `--direction incoming|outgoing|both` | `--id` 使用時の向き。既定値は `both` |
| `--relation RELATION` | `depends_on` などの relation key で絞り込み。複数回指定または comma-separated |
| `--topo` | `depends_on`/`blocks` graph（または `--relation` の subset）の topological order を表示。cycle があれば拒否 |
| `--critical-path` | `depends_on`/`blocks` graph（または `--relation` の subset）の最長 chain を表示。任意で `--chain ID` を root にできる |
| `--path FROM TO` | 2 つの item ID を結ぶ最短の relation chain を表示。全 relation graph（または `--relation` の subset）を双方向に探索 |
| `--key KEY` | ID として扱う detail key。省略時は config の `ids.key`、`api.id_key`、または `id` |
| `--format text|json|jsonl|mermaid|dot` | 出力形式。`--chain`、`--topo`、`--critical-path`、`--path` は `text`、`json`、`jsonl` のみ対応 |
| `--pretty` | JSON を整形して出力 |

`--topo` / `--critical-path` / `--path` は互いに排他であり、`--id`/`--chain`
とも排他です。ただし `--critical-path` だけは `--chain ID` を任意の root
として受け付けます。`--critical-path` の JSON/jsonl 出力には `estimate_sum`
field があり、勝った chain 上の全 item が単純な数値の `estimate:` detail
（`elapsed:` の `Xh`/`Ym` duration 構文ではない）を持つ場合のみ値が入り、
それ以外は `null` です。`--path` の出力は hop の list で、各 hop は直前の
hop との `relation` と `direction`（`incoming`/`outgoing`）を持ちます
（先頭 hop のみどちらも持ちません）。

`check` は存在しない参照 (`W215`)、自己参照 (`W216`)、`parent:` cycle (`W217`)、曖昧な参照 (`W218`)、完了済み item の `depends_on:` prerequisite がまだ open な場合 (`W224`)、`depends_on:`/`blocks:` の複合 cycle (`W227`)、`duplicate_of:` cycle (`W228`)、`replaced_by:` cycle (`W229`)、`follows:` cycle (`W230`)、`realizes:` cycle (`W231`) も報告します。`W244` は、解決済み `follows:` / `replaced_by:` の lifecycle successor が比較可能な暦日で明確に前となる矛盾を報告します。これは evidence のみで relation を書き換えません。

依存関係の動作:

- `depends_on:ID` は `ID` が open の間、現在の item を block します。
- `blocks:ID` は現在の item が open の間、`ID` を block する独立した主張です。
- `health` は block されている open item を `W305` として報告します。
- `links --chain ID` と `deps --root ID` は同じ blocker chain を terminal 向け tree として表示します。
  direct `depends_on:` blocker と inverse `blocks:` blocker の両方を含めます。

### 3.3 `sources`

parse された item の source ownership を表示します。手書きファイル、generated calendar
file、archive file を同時に読むとき、どの item がどのファイル由来か確認するために使います。

```sh
python -m lifetxt sources [path ...]
python -m lifetxt sources "projects/**/*.life.txt" --format json --pretty
python -m lifetxt sources life.txt archive.life.txt --missing-id
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt、directory、glob、または標準入力の `-` |
| `--key KEY` | item ID として表示する detail key。省略時は config の `ids.key`、`api.id_key`、または `id` |
| `--missing-id` | 選択した ID key がない item だけ表示 |
| `--format text|json|jsonl` | 出力形式 |
| `--pretty` | JSON を整形して出力 |

report には source path、line range、選択 ID、parent ID、type、status、title、
indentation level、detail count が含まれます。同じ論理入力集合に対する duplicate ID
と reference check も実行し、warning は stderr に出力します。

### 3.4 `integrity`

選択した入力一式に対して、読み取り専用の data-integrity report を出力します。
最初の実装範囲では、既存の parser / validator、duplicate ID / reference、
attachment、workspace、ticket の検査を、利用できる文脈だけ集約します。
この command は repair、rewrite、migration、archive、recovery、delete を行いません。

```sh
python -m lifetxt integrity [path ...]
python -m lifetxt integrity life.txt --json
python -m lifetxt integrity life.txt --profile strict --json
python -m lifetxt integrity life.txt --verify-files
python -m lifetxt integrity life.txt --ai-context --json
python -m lifetxt integrity life.txt --graph --json
python -m lifetxt integrity plan life.txt
python -m lifetxt integrity apply life.txt --expected-revision HASH --confirm --json
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt file、directory、glob、または config の paths |
| `--json` | `integrity-v1` JSON report を出力 |
| `--profile default\|strict` | default の effective severity を保つか、integrity report 上だけ warning を error に昇格 |
| `--verify-files` | 安価な attachment 検査に加えて `file:` / `dir:` hash も検証 |
| `--ai-context` | AI-safe workspace と Personal AI Memory convention の読み取り専用診断を追加 |
| `--graph` | relation graph の健全性診断（孤立 item、被参照数上位の hub、connected component、`depends_on`/`blocks` の最長 chain）を追加 |

JSON diagnostic には `severity`、`effective_severity`、`code`、
`category`、`message`、`hint`、`source_file`、`line`、`column`、
`item_id`、`check_state`、`details` が含まれます。欠落 file や利用できない
optional context は、黙って省略せず blocked / skipped check として報告します。
strict profile は `lifetxt check` の動作を変更せず、integrity output の
`effective_severity` だけを変更します。

`--ai-context` は `category: ai_context` の診断を追加します。named
workspace が #500 の AI-safe pattern（広い read context と専用の
writable inbox/proposal target）に近いか、Personal AI Memory candidate が
#503 の convention（`person:` と `tag:preference` / `tag:goal` /
`tag:decision` を持つ `N` record）に沿っているかを報告します。この flag は
MCP、proposal、query、write の挙動を変更しません。

`--graph` は `category: graph` の診断を追加します。第二の graph 実装を
持たず、`lifetxt links` 自身の engine（`link_records`、`critical_path`）を
そのまま再利用します: `G002` は relation を1つも持たない、一意な `id:`
を持つ item を列挙します（上限 20 件、それ以上は `details.truncated` が
true になります）。`G003` は relation 数の多い item id 上位 10 件を
列挙します。`G004` は relation graph 全体での connected component 数と
最大 component の size を報告します。`G005` は `depends_on`/`blocks`
の最長 chain の長さと path を報告し、graph に cycle がある場合は
（`check` の `W227` を参照）`warning` severity の `blocked` として報告します。
この flag はどの file も repair・rewrite しません。

`python -m lifetxt integrity plan ...` は `integrity-plan-v1` JSON plan を出力します。
plan は決定的で非変更です。missing ID assignment のような安全な候補は
automatic として分類し、曖昧な reference、sync conflict、欠落 source、
recovery evidence の問題は manual または blocked review item として残します。
file-backed action には、読み取れる場合に現在の expected source revision を含めます。

`python -m lifetxt integrity apply ...` は意図的に狭い apply surface です。
automatic missing-ID assignment repair だけを適用し、明示的な1つの file path、
`--expected-revision`、`--confirm` を必須にします。revision mismatch、parse error、
unsupported repair class は書き込み前に fail closed します。成功時は
before/after revision と assignment records を含む `integrity-apply-v1` result を返します。

## 4. 変換と rendering

### 4.0 `convert`

`convert` は、入力形式と出力形式を明示する標準の変換インターフェースです。
1つ以上のpath（省略時は標準入力）からUTF-8テキストを読み、共有lifetxt item
modelを経由して、1つの変換結果を標準出力または`-o`へ書き出します。

```sh
python -m lifetxt convert --from life --to json life.txt --pretty
python -m lifetxt convert --from json --to life data.json
python -m lifetxt convert --from csv --to jsonl data.csv
cat tasks.md | python -m lifetxt convert --from markdown-task-list --to life
python -m lifetxt convert --from ics --to life calendar.ics
python -m lifetxt convert --from todo --to life todo.txt -o imported.life.txt
python -m lifetxt convert --from life --to todo tasks.life.txt -o exported.todo.txt
```

初期のcanonical format名は`life`、`json`、`jsonl`、`csv`、`ics`、
`markdown-task-list`、`todo`です。すべての組合せを暗黙に保証せず、次の
matrixだけをサポートします。

| 入力 | 対応する出力 |
| --- | --- |
| `life` | `life`、`json`、`jsonl`、`csv`、`ics`、`todo` |
| `json`、`jsonl`、`csv` | `life`、`json`、`jsonl`、`csv` |
| `ics`、`markdown-task-list`、`todo` | `life`、`json`、`jsonl`、`csv` |

`life -> todo`はstrict変換です。[ ]または[x]状態のTaskと、todo.txtで表現
できる日付・優先度・project/context token・単一tokenの`key:value`拡張を出力
します。対応しない種類・状態・詳細がある場合、別の意味へ置き換えたり黙って
削除したりせずに失敗します。失敗時に出力ファイルへ途中結果は書き込みません。
project/context値にはUnicodeを使えますが、空白は含められません。拡張key/value
は各1 tokenで、valueにコロンは含められません。`todo`はすべての入力形式に
対する汎用出力先ではありません。

`ics`はevent専用の出力形式です。ICSで表現できず破棄されるitemがlife.txt
入力に含まれる場合、`convert`は黙って情報を落とさず明示的に失敗します。
未知のformat、非対応の組合せ、不正な入力も明示的に失敗します。life出力の
正規化には`--canonical`、ICSのカレンダー名には`--calendar-name`を使います。

scriptや将来のstateless APIは、同じcapability sourceをJSONで取得できます。

```sh
python -m lifetxt convert --capabilities
```

両方のformatを明示したい場合や、CSVからJSONLのような安全なcross-format
変換には`convert`を使います。従来の`to-*`、`from-*`、`import`、`export`は、
filter、append、format推論、binary archiveなど既存契約を持つconvenience/
workflow entry pointとして引き続き利用できます。特に
`from-markdown --preset github`はGitHub固有のassignee、ref、ID、階層metadataを
追加しますが、標準の`markdown-task-list` decoderはそれらを推測しません。
`sync-ics`は変換ではなく、
network・同期workflowのため、共有変換coreの対象外です。

### 4.1 `to-json`

life.txt を JSON 配列へ変換します。

```sh
python -m lifetxt to-json [path ...] [-o output.json] [--pretty] [filter options]
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt。`-` なら標準入力 |
| `-o`, `--output` | 出力ファイル。省略時は標準出力 |
| `--pretty` | JSON を整形して出力 |
| `--occurrences` | 保存済み item ではなく、計算された agenda occurrence record を出力 |
| `filter options` | `filter` と同じ item filter |

ファイル由来の入力では、各 JSON object に `_source_file` と `_source_line` が含まれます。複数行 record では `_source_end_line` も含まれます。これらは tool 用 metadata であり、`from-json` では life.txt の detail key として扱われません。

`--occurrences` を指定すると、`to-json` は保存済み source item ではなく
計算済み agenda record を出力します。この mode では `--after` と `--before` が
両方必要です。範囲内の対応済み `repeat:` / `RRULE:` を展開し、`agenda` と同じ
filter を適用します。生成された record には、可能な場合 `generated: true`、
`source_id`、`occurrence_start`、`occurrence_end`、`occurrence_index`、
`repeat_rule` が含まれます。

### 4.2 `to-jsonl`

life.txt を JSONL へ変換します。

```sh
python -m lifetxt to-jsonl [path ...] [-o output.jsonl] [--occurrences] [filter options]
```

JSONL の各行は `to-json` と同じ shape で、ファイル由来の入力では `_source_file` と line metadata を含みます。
`--occurrences` 時は各行が 1 つの計算済み agenda occurrence record になり、
`--after` と `--before` が必要です。

### 4.3 `from-json`

JSON item、JSON item 配列、または `{ "items": [...] }` を life.txt に変換します。

```sh
python -m lifetxt from-json [path ...] [-o life.txt]
```

`--canonical` を指定すると、JSON の `indent` から推論できる階層を明示的な `parent:` に変換し、unindented な life.txt を出力します。

### 4.4 `from-jsonl`

JSONL を life.txt に変換します。

```sh
python -m lifetxt from-jsonl [path ...] [-o life.txt]
```

`from-jsonl` も `from-json` と同じ `--canonical` option を受け付けます。

### 4.5 `to-csv`

life.txt を CSV に変換します。CSV は `status`、`type`、`title` と、選択された item に含まれる detail key の列を持ちます。同じ detail key の複数値はセル内 JSON 配列として保存します。複数行の `body:` は quoted CSV cell として保存します。

```sh
python -m lifetxt to-csv [path ...] [-o output.csv] [--occurrences] [filter options]
python -m lifetxt to-csv life.txt --type journal --project research -o journal.csv
```

`--occurrences` を指定すると、`to-csv` は安定した列 schema の agenda
occurrence CSV を出力します。列は `when`、`key`、`line`、`source_id`、
`occurrence_start`、`occurrence_end`、`occurrence_index`、`repeat_rule`、
`status`、`type`、`title`、`blocked`、`blocked_by`、`details`、`text` です。
この mode でも `--after` と `--before` が両方必要です。

### 4.6 `from-csv`

CSV を life.txt に戻します。CSV には `status`、`type`、`title` 列が必要です。それ以外の非空列は detail key として扱います。セルが JSON 配列の場合は、同じ key の複数値として読み込みます。

```sh
python -m lifetxt from-csv [path ...] [-o life.txt]
```

`from-csv` も `--canonical` を受け付けます。

### 4.7 `demo`

有効な demo life.txt を生成します。Web UI demo、screenshot、CLI example、smoke test、空のローカル環境の初期データ作成に使えます。`--count` は item record 数です。`J` record の body continuation がある場合、物理行数は指定件数より多くなることがあります。

```sh
python -m lifetxt demo
python -m lifetxt demo --count 50 --date 2026-07-12 -o demo.life.txt
python -m lifetxt demo --count 20 --date 2026-07-12T09:30 --types T,E,S,M,J
python -m lifetxt demo --count 10 --date 2026-07-13 -o demo.life.txt --append
```

| Option | 意味 |
|---|---|
| `-n`, `--count N` | 生成する item record 数。既定値は 30 |
| `--date VALUE` | 基準 date/datetime。省略時は現在日時 |
| `--types VALUES` | 生成 type を制限。comma-separated または複数回指定 |
| `--seed N` | 決定的な variation seed。既定値は 1 |
| `--project NAME` | 既定の `project:`。既定値は `demo` |
| `--person NAME` | status、message、assignee、attendee、owner で使う person 名。複数回指定可能 |
| `--start-index N` | demo ID の開始番号。省略時は 1、append 時は既存 demo ID の次番号 |
| `-o`, `--output FILE` | stdout ではなく FILE に出力 |
| `--append` | `--output` に追記。`--output` が必須 |
| `--no-check` | 生成 record の validation を省略 |

既定では、出力前に生成 record を validation します。既存 demo file へ追記する場合は `demo_*_NNN` ID を走査し、`--start-index` が未指定なら次の番号から生成します。

### 4.8 `markdown`

選択した field の safe Markdown subset を描画します。この command はファイルを変更しません。raw の title / body / note を読み取り、HTML、plain text、JSON、JSONL として出力します。

```sh
python -m lifetxt markdown [path ...] [--field body] [--format html|text|json|jsonl]
python -m lifetxt markdown life.txt --field all --format json --pretty
python -m lifetxt markdown examples/markdown_life.txt --type journal -o body.html
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt file、directory、glob、または stdin 用の `-` |
| `--field title|body|note|all` | 描画する field。複数回指定または comma-separated。既定は `body` |
| `--format html|text|json|jsonl` | 出力形式。既定は `html` |
| `-o`, `--output` | 出力 file。省略時は stdout |
| `--pretty` | JSON を整形して出力 |
| `filter options` | `filter` と同じ item filter |

JSON / JSONL record には `source`、`line`、`type`、`status`、`title`、
`field`、`index`、`raw`、`html`、`text` が含まれます。Markdown source 内の
raw HTML は escape され、`javascript:` のような unsafe link は link として描画しません。

### 4.9 export filter option

`to-json`、`to-jsonl`、`to-csv`、`markdown` は出力前に item を絞り込めます。

| Option | 意味 |
|---|---|
| `--open` | 未完了 workflow item のみ。対象は `[ ]`、`[/]`、`[>]`、`[?]` |
| `--status VALUE` | status または alias で絞り込み。複数回指定または comma-separated |
| `--type VALUE` | type または alias で絞り込み。複数回指定または comma-separated |
| `--project VALUE` | `project:` で絞り込み。複数回指定または comma-separated |
| `--tag VALUE` | `tag:` で絞り込み。複数回指定または comma-separated |
| `--tag-all VALUE` | 指定した `tag:` をすべて持つ item のみ |
| `--exclude-tag VALUE` | 指定した `tag:` を持つ item を除外 |
| `--user VALUE` | `user/person/owner/assignee/attendee/sender/recipient` を横断して絞り込み |
| `--team VALUE` | `team:` / `group:` または config の team membership で絞り込み |
| `--person VALUE` | `person:` で絞り込み。`S` で `person:` がない場合は `self` |
| `--owner VALUE` | `owner:` で絞り込み。複数回指定または comma-separated |
| `--assignee VALUE` | `assignee:` で絞り込み。複数回指定または comma-separated |
| `--attendee VALUE` | `attendee:` で絞り込み。複数回指定または comma-separated |
| `--detail FILTER` | detail key または `key=value` で絞り込み。複数指定は AND |
| `--text TEXT` | title、元行、detail 値に対する大文字小文字を区別しない部分一致 |
| `--after VALUE` | この時刻以降に関連する item のみ |
| `--before VALUE` | この時刻以前に関連する item のみ |
| `--occurrences` | `to-json`、`to-jsonl`、`to-csv` で、保存済み item ではなく bounded agenda occurrence を出力 |

`--after` と `--before` は `now`、`YYYY-MM-DD`、`YYYY-MM-DDTHH:MM`、
`YYYY-MM-DDTHH:MM:SS`、`YYYY-MM-DDTHH:MM:SS.5`、
`YYYY-MM-DDTHH:MM+09:00`、`YYYY-MM-DDTHH:MM:SS.25+09:00` などを受け付けます。
時刻判定は `agenda` と同じルールを使います。
`on:` のない `at:HH:MM` は日付アンカーを持たないため、片側条件の `--after` /
`--before` では一致対象にしません。

例:

```sh
python -m lifetxt to-json life.txt --open --type task --pretty
python -m lifetxt to-jsonl work.life.txt home.life.txt --project research
python -m lifetxt to-json life.txt --assignee alice --pretty
python -m lifetxt to-json "projects/**/*.life.txt" --team research --tag-all urgent,review
python -m lifetxt to-json life.txt --after now --type event -o future_events.json
python -m lifetxt to-json life.txt --occurrences --after 2026-06-01 --before 2026-06-30 --pretty
python -m lifetxt to-csv life.txt --occurrences --after 2026-06-01 --before 2026-06-30 -o occurrences.csv
```

## 5. iCalendar import / sync

### 5.0 `import`: 統一エントリポイント

`lifetxt import` は下記の `import-ics` に対するルーティング専用の
dispatcher です。第二の ICS/Markdown/Todoist/GitHub 変換実装はなく、
安全に判定できる場合は入力ファイルの拡張子から `--preset` を推測する、
より発見しやすいコマンド名を提供するだけです。

```sh
python -m lifetxt import calendar.ics                       # --preset ics を推測
python -m lifetxt import tasks.md                            # --preset markdown を推測
python -m lifetxt import todoist_export.csv --preset todoist # 明示的な preset が必要
python -m lifetxt import github_issues.json --preset github  # 明示的な preset が必要
```

| 入力 | Preset |
|---|---|
| `*.ics` | `ics`（推測） |
| `*.md`、`*.markdown` | `markdown`（推測） |
| それ以外（`*.csv`、`*.json` を含む） | `--preset ics\|markdown\|todoist\|github` の明示指定が必要 |
| 標準入力からの読み込み（path を指定しない） | 常に `--preset` の明示指定が必要 |

`import` は下記 `import-ics` のすべての option（`-o`/`--output`、`--append`、
`--project`、`--tag`、`--expand-rrule`、`--expand-until`、`--expand-count`、
`--preset`）を受け取り（2 つの subcommand は同じ引数定義を共有します）、
実際の変換・validation・書き込み先の解決・書き込み安全性はそのまま
委譲します。preset をすでに明示しているスクリプトは `import-ics` を
直接使い続けて構いません。`import` は最初の移行を発見しやすくするための
ものであり、`import-ics` を置き換えるものではありません。

### 5.1 `import-ics`

Google Calendar の export などで得られる iCalendar `.ics` ファイルを、
life.txt の event item に変換します。

```sh
python -m lifetxt import-ics [path ...] [-o life.txt] [--append] [--project PROJECT] [--tag TAG]
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 `.ics` ファイル。`-` なら標準入力 |
| `-o`, `--output` | 出力ファイル。省略時は標準出力 |
| `--append` | `--output` を上書きせず追記 |
| `--project PROJECT` | すべての取り込み予定に `project:PROJECT` を追加 |
| `--tag TAG` | すべての取り込み予定に `tag:TAG` を追加。複数回指定可能 |
| `--expand-rrule` | `repeat:RRULE:` を持つ 1 レコードではなく、発生ごとに 1 レコードを書き出す |
| `--expand-until DATE` | この日付まで展開。既定は 1 年先 |
| `--expand-count N` | 1 予定あたりの最大発生数。上限 500 |

変換対応:

| iCalendar field | life.txt output |
|---|---|
| `VEVENT` | `E` item |
| `SUMMARY` | title |
| `UID` | `id:` |
| `DTSTART` / `DTEND` | 時刻付き予定では `from:` / `to:` |
| `DTSTART;VALUE=DATE` | 終日予定では `on:` |
| `LOCATION` | `loc:` |
| `DESCRIPTION` | `note:` |
| `URL` | `url:` |
| `ORGANIZER` | `owner:` |
| `ATTENDEE` | 複数の `attendee:` |
| `CATEGORIES` | 複数の `tag:` |
| `RRULE` | `repeat:RRULE:...` |
| `STATUS:CANCELLED` | `[-]` と `reason:canceled` |
| `STATUS:TENTATIVE` | `[?]` |

注意:

- `VEVENT` component のみを取り込みます。
- Google Calendar の終日 `DTEND` は排他的です。複数日の終日予定は複数の
  `on:` に変換します。
- `TZID` 付きのローカル時刻は書かれている壁時計時刻をそのまま使います。
  UTC の `Z` 付き日時は、実行環境のローカルタイムゾーンへ変換して
  `YYYY-MM-DDTHH:MM` で出力します。
- `RRULE` は `repeat:RRULE:...` として保持します。対応している subset は
  import 時ではなく、`agenda` と time filter で後から展開します。

#### 取り込み時に繰り返し予定を展開する

既定では繰り返し予定は `repeat:RRULE:...` を持つ 1 レコードのままです。
これは簡潔でルールが正本となり、`agenda`・`rrule`・カレンダー表示が
必要に応じて評価します。

`--expand-rrule` を付けると、発生ごとに 1 レコードを書き出します:

```sh
python -m lifetxt import-ics google_calendar.ics --expand-rrule --expand-until 2026-12-31
```

```txt
[ ] E "Team standup" id:standup@example.com_20260706 source:ics uid:standup@example.com from:2026-07-06T09:00 repeat_base:2026-07-06
[ ] E "Team standup" id:standup@example.com_20260708 source:ics uid:standup@example.com from:2026-07-08T09:00 repeat_base:2026-07-06
```

個々の発生を独立して扱いたい場合 —— 系列に触れずに 1 日だけ完了・注記・
日程変更したい場合 —— や、下流のツールが RRULE を評価できない場合に使います。

各発生には次が付きます:

- `UID_YYYYMMDD` 形式の一意な `id:`（発生は UID を共有するため）
- 元の `uid:`。カレンダー上の予定へ辿れます
- 系列の起点を示す `repeat_base:`
- `repeat:` は付きません。個々の発生は系列ではなく確定した日付だからです

1 つのルールがファイルを埋め尽くさないための上限:

| 条件 | 結果 |
|---|---|
| ルールに `COUNT` や `UNTIL` がある | そのまま尊重 |
| どちらもなく `--expand-until` もない | 系列の起点から 1 年 |
| いずれの場合も | 1 予定あたり 500 件が上限 |

`EXDATE` は尊重されるため、フィード側で取り消された発生が実在の予定として
書き出されることはありません。`RDATE`（ルール外に追加された単発の発生）は
まだ展開しません。

展開できないルール（未対応の `FREQ`、開始日時の欠落）を持つ予定は、
削除せず簡潔な形式のまま書き出します。カレンダーの予定を失う方が、
展開されないまま残るより遥かに問題だからです。

`sync-ics --expand-rrule --merge-existing` の再実行は冪等です。日付入りの id が
一致するため、発生は重複せず更新されます。

例:

```sh
python -m lifetxt import-ics google_calendar.ics
python -m lifetxt import-ics google_calendar.ics -o imported_events.life.txt
python -m lifetxt import-ics google_calendar.ics -o life.txt --append --tag google
python -m lifetxt import-ics work.ics personal.ics --project calendar
```

出力例:

```txt
[ ] E "Research Meeting" id:event-1@example.com source:ics uid:event-1@example.com from:2026-06-08T13:00 to:2026-06-08T14:30 loc:"Meeting Room A" owner:"Prof. Smith" attendee:Alice tag:google
```

### 5.2 `sync-ics`

1 つ以上の iCalendar URL を取得し、生成用 life.txt ファイルを再生成します。
定期同期ではこの方式を推奨します。出力ファイルを上書きするため、実行するたびに
同じ予定が重複追記されません。

```sh
python -m lifetxt sync-ics --url-env LIFETXT_GOOGLE_CAL_ICS -o .generated/google_calendar.life.txt --cache-dir .cache/lifetxt --tag google
```

| Option | 意味 |
|---|---|
| `--url URL` | 取得する iCalendar URL。複数回指定可能 |
| `--url-env ENVVAR` | iCalendar URL を入れた環境変数。複数回指定可能 |
| `-o`, `--output` | 生成する life.txt 出力。省略時は標準出力 |
| `--cache-dir DIR` | 取得した生の `.ics` snapshot を保存する directory |
| `--dry-run` | 取得して生成結果を表示するが、出力ファイルと cache は書かない |
| `--project PROJECT` | すべての同期予定に `project:PROJECT` を追加 |
| `--tag TAG` | すべての同期予定に `tag:TAG` を追加。複数回指定可能 |
| `--expand-rrule`、`--expand-until DATE`、`--expand-count N` | 発生ごとに 1 レコードを書き出す。詳細は 5.1 を参照。`--merge-existing` との併用は冪等 |
| `--timeout SECONDS` | 取得 timeout。既定値は 30 |
| `--user-agent VALUE` | HTTP User-Agent header |

秘密 iCalendar URL は、shell history、script、document に残さないために
`--url-env` で渡すことを推奨します。

PowerShell 例:

```powershell
$env:LIFETXT_GOOGLE_CAL_ICS = "https://calendar.google.com/calendar/ical/..."
New-Item -ItemType Directory -Force .generated, .cache/lifetxt
python -m lifetxt sync-ics --url-env LIFETXT_GOOGLE_CAL_ICS -o .generated/google_calendar.life.txt --cache-dir .cache/lifetxt --tag google
python -m lifetxt check life.txt .generated/google_calendar.life.txt
python -m lifetxt agenda life.txt .generated/google_calendar.life.txt --around now --window 1d
```

定期同期する場合は、同じ内容を `.ps1` にして Windows Task Scheduler で実行します。
手書きの item はメインの `life.txt` に残し、ICS 由来の item は
`.generated/*.life.txt` に分離してください。`agenda`、`filter`、`to-json`、
`check` などは両方のファイルを同時に渡せます。

Current additions:

- `import-ics --preset markdown|todoist|github` can import Markdown task lists,
  Todoist CSV exports, and GitHub Issues JSON exports as `T` items.
- ICS-derived records now include `source:ics` and `uid:` metadata.
- `sync-ics --merge-existing --soft-delete-missing` preserves comments in the
  generated output, updates matching UID-backed records, and marks missing
  `source:ics` events as `[-] reason:missing_from_feed`.

## 6. `filter`

解析済みの life.txt item を絞り込み、結果を life.txt、JSON、JSONL で出力します。
条件に合う部分集合を別の `life.txt` として保存したい場合に使います。

```sh
python -m lifetxt filter [path ...] [filter options] [--format life|json|jsonl] [-o output]
```

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt。`-` なら標準入力 |
| `--format life` | 一致した life.txt 行を出力。既定値 |
| `--format json` | JSON 配列で出力 |
| `--format jsonl` | JSONL で出力 |
| `--format table` | STATUS/TYPE/TITLE/PROJECT の table を出力 (`--width` 80 未満では compact な1行形式) |
| `--width N` | `--format table` の列幅 (文字数)。既定値 `0` は terminal width を自動検出 |
| `--limit N` | 出力する item を最大 N 件に制限 (`0` は無制限) |
| `-o`, `--output` | 出力ファイル。省略時は標準出力 |
| `--pretty` | JSON を整形して出力 |
| `--canonical` | 元行ではなく、明示的な `parent:` を使う unindented life.txt 行を再生成 |

filter option は 4.8 の export filter option と同じです。
`--format life` では、一致した item の元行を既定で保持します。
引用や空白を正規化したい場合は `--canonical` を使います。
階層も正規化したい場合は `--canonical` を使います。出力では indentation を使わず、推論済みまたは明示済みの `parent:` を detail として書きます。
terminal で素早く確認したい場合は `--format table` が便利です。`agenda` や
`stats` の table と同様、狭い terminal (または `--width 80` 未満) では
自動的に compact な1行形式に切り替わります。

例:

```sh
python -m lifetxt filter life.txt --open --type task -o open_tasks.life.txt
python -m lifetxt filter life.txt --open --type task --canonical -o canonical_tasks.life.txt
python -m lifetxt filter life.txt --assignee alice -o alice_items.life.txt
python -m lifetxt filter life.txt --after now --type event -o future_schedule.life.txt
python -m lifetxt filter life.txt --type status --person self -o my_status.life.txt
python -m lifetxt filter work.life.txt home.life.txt --project research --format json --pretty
```

## 7. `status`

`person:` ごとの最新 `S` status / presence record を表示します。

```sh
python -m lifetxt status [path ...] [--format text|json|jsonl] [--person PERSON] [--active] [--pretty]
```

選択ルール:

- type `S` の item だけを対象にします。
- `person:` ごとに group 化します。
- `person:` がない場合は `self` として扱います。
- `from:` が最も新しい item を最新として選びます。
- `--active` を指定すると、`to:` を持つ終了済み log は除外します。

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt。`-` なら標準入力 |
| `--format text` | 表で表示 |
| `--format json` | JSON 配列で表示 |
| `--format jsonl` | JSONL で表示 |
| `--person PERSON` | 特定 person のみ表示 |
| `--active` | `to:` のない現在有効な status item のみ対象 |
| `--pretty` | JSON を整形して出力 |

例:

```sh
python -m lifetxt status life.txt
python -m lifetxt status life.txt --active
python -m lifetxt status life.txt --person self
python -m lifetxt status life.txt --format json --pretty
```

## 8. `notify`

type `M` の通知対象を 1 回表示するか、`--watch` で常駐 polling します。

```sh
python -m lifetxt notify [path ...] [--recipient PERSON] [--watch]
python -m lifetxt notify life.txt --recipient self --email --email-to me@example.com --dry-run
python -m lifetxt notify life.txt --watch --once --state-file .generated/notifications.json
python -m lifetxt notify life.txt --watch --email --email-to me@example.com --interval 60
```

選択ルール:

- type `M` の item だけを対象にします。
- open workflow status (`[ ]`、`[/]`、`[>]`、`[?]`) だけを対象にします。
- `recipient:` が選択 recipient と一致する必要があります。
- `notify_at:` は単一通知時刻として扱います。
- `notify_from:` / `notify_to:` は通知期間として扱います。
- `ack:` がある item は通知済みとして除外します。
- 未来の `snooze_until:` がある item は、その時刻まで抑止します。

| Option | 意味 |
|---|---|
| `path ...` | 入力 life.txt。`-` なら標準入力 |
| `--recipient PERSON` | 通知対象者。省略時は config の `notifications.recipient` または `user.name` |
| `--lookahead VALUE` | 未来方向の通知検出幅。例: `0m`、`5m`、`1h` |
| `--grace VALUE` | 過去方向の取りこぼし許容幅 |
| `--watch` | 終了せず繰り返し polling |
| `--once` | `--watch` と併用し、1 回だけ poll して seen-state を更新して終了 |
| `--interval SECONDS` | `--watch` の polling 秒数 |
| `--desktop` | 対応環境では簡易 desktop 通知も表示 |
| `--email` | 通知対象を plain text email としてまとめて送信 |
| `--email-to ADDRESS[,ADDRESS...]` | email 宛先。省略時は `notifications.email.to` |
| `--email-subject TEXT` | email subject のベース。省略時は `notifications.email.subject` |
| `--smtp-host-env ENVVAR` | SMTP host を格納する環境変数。省略時は `notifications.email.smtp_host_env` または `LIFETXT_SMTP_HOST` |
| `--smtp-user-env ENVVAR` | SMTP username を格納する環境変数。省略時は `notifications.email.smtp_user_env` または `LIFETXT_SMTP_USER` |
| `--smtp-pass-env ENVVAR` | SMTP password を格納する環境変数。省略時は `notifications.email.smtp_pass_env` または `LIFETXT_SMTP_PASS` |
| `--smtp-port PORT` | 明示的な SMTP port（例: STARTTLS の `587`）。省略時は `notifications.email.smtp_port`、それも無ければ既存の既定 port |
| `--dry-run` | `--email` 時に SMTP 接続せず、送信予定本文を表示 |
| `--state-file PATH` | `--watch` の通知済み ID を保存する JSON file |
| `--no-state` | `--watch` で通知済み状態を保存しない |
| `--format text|json|jsonl` | one-shot mode の出力形式 |
| `--pretty` | JSON を整形して出力 |

例:

```sh
python -m lifetxt notify life.txt --recipient self
python -m lifetxt notify life.txt --recipient self --format json --pretty
python -m lifetxt notify life.txt --watch --interval 30
python -m lifetxt notify life.txt --watch --once --state-file .generated/notifications.json
python -m lifetxt notify life.txt --email --email-to me@example.com --dry-run
```

email 通知は SMTP 認証情報を環境変数から読みます。life.txt 本文や config には
秘密情報を保存せず、必要に応じて `notifications.email.*` で環境変数名だけを
変更してください。

## 9. `agenda`

日時範囲に関連する item を表示します。

```sh
python -m lifetxt agenda [path ...] [range options] [filter options] [output options]
```

範囲判定ルール:

- `from/to` は期間として扱います。
- `on` は終日範囲として扱います。
- `due`、`do`、`at`、`moved_to` は時点または終日範囲として扱います。
- type `S` で `to:` がない item は、`from:` 以降継続中として扱います。
- `at:HH:MM` は `on:` があればその日付と組み合わせ、なければ指定範囲内の各日付と組み合わせます。
- simple `repeat:` の `daily`、`weekly`、`monthly`、`yearly`、`weekdays` は展開します。
- `interval:`、`until:`、`count:` は simple repeat の展開を制限します。
- `repeat:RRULE:...` は dependency-free subset として
  `FREQ=DAILY|WEEKLY|MONTHLY|YEARLY`、`INTERVAL`、`COUNT`、`UNTIL`、
  daily/weekly の `BYDAY` を展開します。
- `on:` のない floating `at:` repeat は、両端がある bounded agenda range の中だけで展開します。

### 9.1 範囲オプション

| Option | 意味 |
|---|---|
| `--from VALUE` | 範囲開始。`now`、`YYYY-MM-DD`、`YYYY-MM-DDTHH:MM` |
| `--to VALUE` | 範囲終了。`now`、`YYYY-MM-DD`、`YYYY-MM-DDTHH:MM` |
| `--after VALUE` | `agenda` では `--from` の alias。filter preset と共有するときに便利 |
| `--before VALUE` | `agenda` では `--to` の alias。filter preset と共有するときに便利 |
| `--around VALUE` | 範囲中心。省略時は `now` |
| `--window VALUE` | `--around` の半幅。省略時は `1h` |

`--from/--to`、`--after/--before`、または `--around` のいずれかを使います。
同じ command で `--from` と `--after`、または `--to` と `--before` は混在できません。
範囲指定がない場合は `--around now --window 1h` と同じ扱いです。

`--window` の duration:

| Form | 意味 |
|---|---|
| `15s` | 15 秒 |
| `30m` | 30 分 |
| `2h` | 2 時間 |
| `1d` | 1 日 |
| `1w` | 1 週間 |
| `1mo` | 1 か月。30 日として近似 |
| `1y` | 1 年。365 日として近似 |
| `30` | 30 分 |

例:

```sh
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06
python -m lifetxt agenda life.txt --after 2026-06-06 --before 2026-06-06
python -m lifetxt agenda life.txt --from 2026-06-06T13:00 --to 2026-06-06T18:00
python -m lifetxt agenda life.txt --from 2026-06-06T13:00:30.25+09:00 --to 2026-06-06T18:00:00.5+09:00
python -m lifetxt agenda life.txt --around now --window 2h
python -m lifetxt agenda life.txt --around now --window 1w
python -m lifetxt agenda life.txt --from 2026-06-01 --to 2026-06-30 --type habit
```

### 9.2 フィルタオプション

| Option | 意味 |
|---|---|
| `--open` | 未完了 workflow item のみ表示。対象は `[ ]`、`[/]`、`[>]`、`[?]` |
| `--status VALUE` | status または alias で絞り込み。複数回指定または comma-separated |
| `--type VALUE` | type または alias で絞り込み。複数回指定または comma-separated |
| `--project VALUE` | `project:` で絞り込み。複数回指定または comma-separated |
| `--tag VALUE` | `tag:` で絞り込み。複数回指定または comma-separated |
| `--tag-all VALUE` | 指定した `tag:` をすべて持つ item のみ |
| `--exclude-tag VALUE` | 指定した `tag:` を持つ item を除外 |
| `--user VALUE` | user 関連 detail を横断して絞り込み |
| `--team VALUE` | `team:` / `group:` または config の team membership で絞り込み |
| `--person VALUE` | `person:` で絞り込み。複数回指定または comma-separated |
| `--owner VALUE` | `owner:` で絞り込み。複数回指定または comma-separated |
| `--assignee VALUE` | `assignee:` で絞り込み。複数回指定または comma-separated |
| `--attendee VALUE` | `attendee:` で絞り込み。複数回指定または comma-separated |
| `--detail FILTER` | detail key または `key=value` で絞り込み。複数指定は AND |
| `--text TEXT` | title、元行、detail 値に対する大文字小文字を区別しない部分一致 |
| `--blocked [only|hide|all]` | dependency-blocked record を絞り込み。単独の `--blocked` は `--blocked only` と同じ |
| `--unblocked` | `--blocked hide` の後方互換 alias |

例:

```sh
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --open
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --status todo --type task
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --project research --tag urgent
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --assignee alice
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --detail priority=A --text report
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --person alice
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --blocked
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --blocked hide
```

`--detail key` は key の存在を確認します。`--detail key=value` は detail value の完全一致です。
複数の `--detail` は AND 条件です。

### 9.3 出力オプション

| Option | 意味 |
|---|---|
| `--format text` | 表で表示 |
| `--format life` | 一致した元の life.txt item 行を表示 |
| `--format json` | JSON 配列で表示 |
| `--format jsonl` | JSONL で表示 |
| `-o`, `--output` | 出力ファイル。省略時は標準出力 |
| `--pretty` | JSON を整形して出力 |
| `--width N` | text 出力を指定した terminal width 向けに整形 |

agenda の JSON / JSONL record は、open item が open な `depends_on:` または
`blocks:` 関係で block されている場合に `blocked: true` と `blocked_by` 配列を
含めます。repeat から生成された occurrence には、可能な場合 `source_id`、
`occurrence_start`、`occurrence_end`、`occurrence_index`、`repeat_rule` も含めます。
text 出力では短い `blocked` 列で同じ状態を表示します。`--format life` は保存されている元の item 行をそのまま出力します。

例:

```sh
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --format life
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --format json --pretty
python -m lifetxt agenda life.txt --around now --window 1w --format life -o agenda.life.txt
python -m lifetxt agenda life.txt --around now --window 1d --width 70
```

## 10. `assist`

フラグまたは対話入力で life.txt item を作成・更新します。

```sh
python -m lifetxt assist [options]
```

### 10.1 非対話で作成

```sh
python -m lifetxt assist --type task --title "Write Report" --due 2026-06-12 --project university
python -m lifetxt assist --type status --title "Working" --from 2026-06-06T14:00 --state busy --person self
python -m lifetxt assist --type message --title "Review Slides" --sender self --recipient alice --notify-at 2026-06-06T09:00
python -m lifetxt assist --type journal --title "Research day" --on 2026-06-23 --body-file notes.md
python -m lifetxt assist --type habit --title "Review" --rrule "FREQ=WEEKLY;BYDAY=MO;COUNT=4"
```

基本オプション:

| Option | 意味 |
|---|---|
| `-s`, `--status` | status または alias。例: `[ ]`、`done`、`note` |
| `-t`, `--type` | type または alias。例: `T`、`task`、`status` |
| `--title` | item title |
| `-d`, `--detail` | `key=value` または `key:value`。複数回指定可能 |
| `-o`, `--output` | 生成行をファイルに追記 |
| `--append` | 生成行をファイルに追記 |
| `--no-check` | 生成行の validation を省略 |
| `--body-file FILE` | UTF-8 text file から複数行 `body:` を読み込む |
| `--body-stdin` | 標準入力から複数行 `body:` を読み込む |
| `--rrule VALUE` | `repeat:RRULE:...` を設定する。`RRULE:` prefix は省略可能 |

known detail key には直接フラグもあります。各フラグは複数回指定できます。

```txt
--id --parent --ref --depends_on --blocks --related --created --updated --done --due --do --from --to
--state --user --person --owner --assignee --attendee --sender --recipient --team --group --service --channel
--visibility --notify_at --notify_from --notify_to --ack --snooze_until --on --at --repeat
--interval --until --count
--project --context --loc --priority --progress --est --elapsed --tag --note --body --mood --weather --url
--reason --moved_to
```

underscore を含む detail key には hyphen alias も使えます。例:
`--notify-at`、`--notify-from`、`--snooze-until`。

### 10.2 対話で作成

```sh
python -m lifetxt assist --interactive
python -m lifetxt assist --interactive --append life.txt
```

対話ヘルプ:

| Input | 意味 |
|---|---|
| `?` | 現在の prompt に応じた help |
| `?type` | type help |
| `?status` | status help |
| `?detail` | 推奨 detail key |
| `?all` | known detail key 全体 |
| `?due` | detail key 個別 help |
| `body<<` | 複数行 `body:` 入力を開始。`.` だけの行で終了 |

対応 terminal では、Tab で type、status、detail-key 候補を補完できます。
Up/Down で入力履歴を呼び出せます。`--no-completion` で補完と line editing を無効化できます。

### 10.3 既存 item の更新

行番号または `id:` で item を選択して更新します。

```sh
python -m lifetxt assist --update life.txt --line 3 --title "New Title"
python -m lifetxt assist --update life.txt --match-id task_001 --status done --done 2026-06-06
python -m lifetxt assist --update life.txt --match-id task_001 --add-detail tag=important
python -m lifetxt assist --update life.txt --match-id task_001 --remove-detail tag
python -m lifetxt assist --update life.txt --match-id task_001 --output updated_life.txt
```

更新オプション:

| Option | 意味 |
|---|---|
| `--update FILE` | 既存 life.txt を読み込んで更新 |
| `--line N` | `N` 行目の item を選択 |
| `--match-id ID` | `id:` が `ID` と完全一致する item を選択。完全一致が無い場合は、`ID` を一意な prefix として持つ item を選択 |
| `--add-detail key=value` | detail value を追加 |
| `--remove-detail key` | 指定 key の value をすべて削除 |
| `--output FILE` | 更新後のファイル全体を別ファイルに書き出し |

`--output` がない場合、update mode は入力ファイルへ書き戻します。

#### Short ID prefix による選択

`--match-id`（および `start`/`done`/`complete` が受け付ける `ID` positional
argument）は完全な `id:` value を必要としません。effective item set の中で
一意であれば、より短い prefix でも動作します:

```sh
python -m lifetxt done life.txt task_01J   # id:task_01JZY5M93PK17C7BA4M8 に一致
```

解決順序は常に「完全一致を優先し、その次に一意な prefix」です:

1. 入力した文字列と完全一致する `id:` value が常に優先されます。他の item が
   より短い `id:` でその文字列を prefix match する場合でも同様です。
2. それ以外の場合、入力した文字列を prefix に持つ item がちょうど1件である
   必要があります。

複数の item に一致する prefix は、推測せず拒否されます:

```text
ERROR: Ambiguous ID prefix `task_a`.

Matches:
  task_a12345
  task_a16789

Use a longer prefix.
```

これは全ての ID selection command が共有する単一の resolver
（`lifetxt.ids.resolve_item_by_id`）によるもので、`--match-id`/`ID` はどこでも
同じ挙動をします。保存される `id:` value や machine-readable output は
影響を受けません -- 入力する selector だけが prefix を受け付けます。

## 11. `serve`

任意機能の FastAPI REST API とブラウザGUIを起動します。

先にWeb依存を入れます。

```sh
pip install -r requirements-web.txt
```

server を起動します。

```sh
python -m lifetxt serve life.txt --host 127.0.0.1 --port 8000
LIFETXT_API_TOKEN=change-me python -m lifetxt serve life.txt --host 0.0.0.0 --token-env LIFETXT_API_TOKEN
```

ブラウザで `http://127.0.0.1:8000/` を開きます。

### 11.0 `web`: ブラウザを一発で開くコマンド

`lifetxt web` は `serve` と全く同じ server を起動し、そのままデフォルトの
ブラウザで開きます。第二の Web 実装ではなく、同じランタイムの上に乗った
薄いランチャーです。

```sh
python -m lifetxt web life.txt
python -m lifetxt web life.txt --no-open   # ブラウザを開かずに server だけ起動
```

`web` は `serve` と同じ `path ...`、`--write-file`、`--host`、`--port`、
`--read-only`、`--token-env`、`--insecure-public` を受け取り（2 つの
subcommand は同じ引数定義を共有します）、既定では loopback に bind し、
下記の安全性に関する挙動もすべて共有します。server 自身の `/api/health`
route が応答するのを待ってからブラウザを開くため、まだ準備できていない
タブが開かれることはありません。`--mcp` など server/deployment 向けの
起動には `serve` を直接使ってください（`web` には `--mcp` はありません）。

| Option | 意味 |
|---|---|
| `path ...` | 読み込む life.txt ファイル。省略時は `life.txt` |
| `--write-file FILE` | 作成、更新、削除に使うファイル |
| `--host HOST` | bind host。既定値は `127.0.0.1` |
| `--port PORT` | bind port。既定値は `8000` |
| `--read-only` | `/api/check-line` 以外の write endpoint を無効化。公開用・常時表示用に便利 |
| `--token-env ENVVAR` | API bearer token を環境変数から読み込む |
| `--insecure-public` | token なしの非 loopback writable server を明示的に許可する |
| `--mcp` | FastAPI HTTP server の代わりに stdio MCP server を起動 |

`--host 0.0.0.0` など非 loopback に bind する writable server は、
`--token-env ENVVAR`、`--read-only`、または明示的な `--insecure-public`
のいずれかが必要です。

REST API は `/api/items`、`/api/agenda`、`/api/status`、`/api/health` を提供します。
詳細は [web.md](./web.md) を参照してください。

Browser GUI には header Workspace、中央の record modal、URL/config 由来の
view preset、Review filter と Markdown copy、設定可能な Dashboard card と
theme token、`Ctrl+K` fuzzy Command Palette、recently opened records、
undo history、browser notifications、Graph、display mode、kiosk mode があります。
複数 file を読み込む場合は `path ...` と `--write-file FILE` を併用すると、
generated/read-only file を表示しつつ、編集は hand-maintained file だけに限定できます。

### 11.1 `mcp`

MCP-compatible AI client から life.txt を操作するための JSON-RPC stdio server を起動します。
core package だけで動作し、FastAPI / uvicorn は不要です。

```sh
python -m lifetxt mcp life.txt
python -m lifetxt mcp life.txt .generated/google_calendar.life.txt --write-file life.txt
python -m lifetxt serve life.txt --mcp
python -m lifetxt mcp "projects/**/*.life.txt" --write-file life.txt --read-only
python -m lifetxt mcp life.txt --profile assist
```

`--profile {read,assist,full}` は、接続した client がどの tool を見て呼び出せるかを
制御します。tool 一覧の提示時と実際の呼び出し時の両方で判定されます:

| Profile | 許可される範囲 |
|---|---|
| `read` | すべての read-only tool。`--read-only` と同じ意味。 |
| `assist` | すべての read-only tool に加えて `stage_proposal`（Unified Inbox に proposal を stage するだけで、life.txt には直接書き込まない）。 |
| `full` | すべて（`--profile`/`--read-only` のどちらも指定しない場合の default）。 |

read/write のどちらにも明示的に分類されていない tool は、`read` と `assist` では
default で到達不能です。`--read-only` は `--profile read` と同じ意味で、
`--read-only` と別の `--profile` を同時に指定すると拒否されます。詳細は
`docs/ja/ai-integration.md` の Section 6 を参照してください。

`--no-open-world` は outbound な network call を行う tool（`remote_test_connection`、
`remote_list_resources`、`remote_get_resource`）を `--profile` に関わらずすべて拒否します。
どの profile とも独立しており、組み合わせて使えます -- 接続した client を local workspace のみに
sandbox し、network への到達を一切許可したくない場合に使ってください:

```sh
python -m lifetxt mcp life.txt --profile read --no-open-world
```

`--profile` および `resources/list`/`resources/read` が制御するのは到達可能な *tool*/resource
だけであり、到達可能な tool が返す *data* は制御しません -- read-only tool と resource はどれも
profile に関わらず起動時に読み込んだ全 source の完全な raw content を返します。client に見える
data を制限したい場合は `--profile` ではなく named workspace を使ってください。詳細は
`docs/ja/ai-integration.md` の Section 6-7 を参照してください。

主な tool は `list_items`、`get_item`、`check_line`、`parse_item`、
`create_item`、`update_item`、`mark_done`、`complete_item`、`delete_item`、`get_agenda`、
`get_review`(`review --format json` / `GET /api/review` と同形の週次・月次
review report)、`get_graph`、`get_blockers`、`list_links`、`list_status`、
`list_notifications`、および type `M` message 操作です。`complete_item` は
repeat 付き task のインスタンスを完了し次回インスタンスを生成します（repeat
が無ければ `mark_done` と同じ動作）。複数 file を読み込んだ場合、read tool は全 file を走査し、
write tool は `--write-file` のみを変更します。`--profile read`（または同じ意味の
`--read-only`）を付けると write tool を無効化し、`--profile assist` なら proposal の
stage だけを許可します。

### 11.2 `ai setup generic`

現在の workspace に対する正確な `lifetxt mcp` command と、汎用的な MCP client
configuration を表示します。file への書き込みは一切行いません。

```sh
python -m lifetxt ai setup generic life.txt
python -m lifetxt ai setup generic life.txt --profile assist
python -m lifetxt ai setup generic life.txt --format json
```

`--profile` の default は `read` です。`--write-file` で表示される write target
を上書きできます。`--format json` を指定すると、整形された text の代わりに
`{"command": [...], "mcp_client_config": {...}}` を返します。

### 11.3 `ai setup claude` / `ai setup gemini`

`ai setup generic` の provider 別 variant です。同じ `mcpServers`
configuration に加えて、各 provider 固有の config file の場所と CLI からの
setup command を表示します。どちらも file への書き込みは一切行わず、
print/copy のみです。MCP の domain authorization も変更しません --
command/config の syntax が異なるだけです。

```sh
python -m lifetxt ai setup claude life.txt
python -m lifetxt ai setup gemini life.txt --profile assist
```

`ai setup claude` は `claude_desktop_config.json` の OS 別 path（macOS、
Windows、Linux）、project scope の `.mcp.json` の path、および対応する
`claude mcp add --transport stdio ...` command を表示します。

`ai setup gemini` は Gemini CLI の `settings.json` の user scope と
project scope の path、および対応する `gemini mcp add ...` command を
表示します。

どちらも `ai setup generic` と同じ `--write-file`、`--profile`（default
`read`）、`--format text|json` flag を受け付けます。

### 11.4 `ai doctor`

direct MCP 接続のために workspace が正しく読み込め、write target が一意に解決
できるかを確認します。file への書き込みは一切行いません。

```sh
python -m lifetxt ai doctor life.txt
python -m lifetxt ai doctor life.txt --write-file life.txt --format json
```

input file ごとの check（found/parsed）、`write-target` check（解決できた場合は
その値、できない場合は `lifetxt mcp` 自身が出すのと同じ `--write-file` 必須の
error）、そして外部/信頼できない client 向けに `read` を推奨する `profile` check
を表示します。`--format json` を指定すると check を JSON array で返します。

## 12. `config`

外部 JSON config を作成または表示します。

```sh
python -m lifetxt config init -o .lifetxt.json
python -m lifetxt --config .lifetxt.json config show
```

| Option | 意味 |
|---|---|
| `config init -o FILE` | starter config を FILE に作成。省略時は `.lifetxt.json` |
| `config init --force` | 既存 config file を上書き |
| `config show` | 読み込まれた config を JSON として表示 |

主な config key:

| Key | 意味 |
|---|---|
| `paths` | life.txt 読み込み系 command の default input files |
| `write_file` | `serve` の default writable file |
| `user.name` | 自身の標準ユーザ名 |
| `users`, `teams`, `tags` | user alias、team membership、tag alias/group |
| `message.default_sender` | type `M` 作成時の default `sender:` |
| `timer.state_file` | `timer` の常駐状態を保存する JSON ファイル |
| `attachments.*` | `file:` / `dir:` の設定。`ignore`、`max_files`、`max_bytes` |
| `tui.*` | TUI の既定値。`theme`、`keymap`、`glyphs`、`limit`、`agenda_window`、`session`、`session_file`、`bindings` |
| `notifications.*` | `notify` と Web 通知の既定値 |
| `ids.auto`, `ids.key`, `ids.prefixes` | 自動IDと ID key の設定 |
| `api.id_key` | Web API / id-based operation が使う ID key |
| `web.*` | `serve` と Web UI の既定値。`web.theme.*` と `web.dashboard.*` で見た目と Dashboard を調整 |
| `sync_ics.*` | `sync-ics` の default source / output / cache |

top-level `generated_paths` または `sync_ics.generated_paths` に含まれる file は、
通常の変更系 command (`assist`, `done`, `archive`, `assign`, `tag`, `batch`,
`migrate`, `encrypt`, `decrypt`) では generated/read-only として扱われ、
変更を拒否します。`sync-ics` は generated file を出力するための例外ですが、
OS 上で read-only の file は拒否します。

### 12.1 設定値の解決順序

同じ設定項目(例: `self` として使う名前や、`quick` で新規項目に付与する
project)は、最大4つのレベルで指定できます。複数レベルで値が指定された場合、
lifetxt は優先度の高い順に次のように解決します。

1. **CLI フラグ** — 実行するコマンドに直接渡すフラグ。
   例: `lifetxt quick "牛乳を買う" --project errands`、
   `lifetxt agenda --person alice`
2. **Config JSON の defaults** — 読み込んだ `.lifetxt.json` の `defaults`
   (および `user`、`message` など関連セクション)の値。
   例: `"defaults": {"person": "self", "timezone": "Asia/Tokyo"}`
3. **`#!` file-level directive** — life.txt file 先頭の directive 行。
   例: `#! self: alice`、`#! project: research`、`#! timezone: UTC`。
   その file 内でのみ有効です。
4. **組み込みの既定値** — 他のどのレベルにも値がない場合に使われる
   ハードコードされた fallback。例: person `"self"`、timezone `"UTC"`。

例: life.txt file 先頭が `#! project: research` でも、
`lifetxt quick "アウトライン作成" --project writing` を実行すると、
CLI フラグが優先されるため item は `writing` に分類されます。
`--project` を省略し、config file に `"defaults": {"project": "misc"}` が
あり file 側に `#! project:` directive が無い場合は `misc` に分類されます。
上位3レベルのいずれにも project の指定が無ければ、その item に project は
付きません。

`lifetxt config init` は config file 書き込み後にこの解決順序を
リマインダーとして表示します。`lifetxt init` は starter life.txt
(`#! self:` / `#! timezone:` / `#! project:` directive 付き)と対応する
`.lifetxt.json` (`defaults.person` / `defaults.timezone` 付き)を同時に
作成するため、新規ユーザーは3つの設定レベルを並べて確認できます。

## 13. CUI 拡張

### 13.1 `tui`

`tui` は未完了 task、現在時刻付近の agenda、active な `S` status を扱う対話的な端末 workspace です。

```sh
python -m lifetxt tui [path ...]
python -m lifetxt tui life.txt --theme dark --limit 15
python -m lifetxt tui life.txt --keymap vim --agenda-window 1d
python -m lifetxt tui life.txt --glyphs ascii
python -m lifetxt tui life.txt --plain > snapshot.txt
```

端末上では `tui` は対話的な workspace を起動します。画面下部に常駐する input bar、
fuzzy 補完付きの slash command palette、入力に追従する live filter、section header 付きの
単一 scroll list、選択行の inspector panel で構成されます。
stdout が TTY でない場合 (pipe や redirect) や `--plain` 指定時は、代わりに plain text の
dashboard snapshot を 1 回出力するため、`python -m lifetxt tui > snapshot.txt` も従来どおり動作します。

#### Remote mode (`--remote-url`)

`tui` は local file の代わりに、remote な `lifetxt serve` workspace に対して HTTP(S) 経由で動作させることもできます。

```sh
python -m lifetxt tui --remote-url https://lifetxt.example.internal
python -m lifetxt tui --remote-url http://127.0.0.1:8765
python -m lifetxt tui --remote-url http://lifetxt.wg-internal:8080 \
    --remote-user alice --allow-insecure-remote-http
```

- `--remote-url` を指定すると remote mode になります。省略した場合、local な `tui` の挙動は完全に従来どおりです。
- `--remote-user` は HTTP Basic Auth の username を設定します（例: Apache reverse proxy が要求するもの）。password を CLI 引数の literal 値として渡すことはできません。`LIFETXT_REMOTE_TUI_PASSWORD` 環境変数、または `--remote-password-env` で指定した変数から読み込みます。
- loopback 以外の host への plain HTTP は `--allow-insecure-remote-http` を明示的に指定しない限り拒否されます。これは WireGuard tunnel など、別の layer で既に保護されている接続のみを想定した opt-in です。HTTPS がより安全な default であることに変わりはなく、このフラグは public host への plain HTTP を安全にするものではありません。
- remote mode は server の既存の REST API（`GET /api/items`、`PUT`/`DELETE .../api/items/id/{id}`、`POST /api/items`）と、既存の file 全体の `If-Match`/`X-Lifetxt-Revision` precondition contract を再利用します。session が最後に読み込んで以降 file が変更されていた場合、write は conflict として拒否され、黙って上書きされたり自動的に retry されたりすることはありません。
- interactive curses workspace が必須です。remote mode で `--plain` や pipe/redirect された出力はサポートされません。

**参照 deployment。** 想定している topology は、private network からのみ到達可能な personal server です。

```text
Remote client
  lifetxt tui --remote-url http://lifetxt.wg-internal:8080 --remote-user alice \
      --allow-insecure-remote-http
      |
      | HTTP over WireGuard（tunnel layer で既に暗号化済み）
      v
Apache :8080  (HTTP Basic Auth)
      |
      | reverse proxy
      v
127.0.0.1:8765  lifetxt serve
      |
      v
server 側の authoritative な life.txt/workspace
```

plain HTTP 上での Basic Auth がここで許容されるのは、WireGuard が既に link を暗号化しているためです。それ以外の場合、password は容易に復元可能な encoding で送信されるだけです。この topology の Apache endpoint を public Internet に直接公開しないでください。

**操作と revision safety。** remote mode は server の既存の REST API（`GET /api/items`、`PUT`/`DELETE .../api/items/id/{id}`、`POST /api/items`）と、既存の file 全体の `If-Match`/`X-Lifetxt-Revision` precondition contract を再利用します。TUI 専用に新しい protocol を発明したものではなく、`lifetxt serve` deployment がすでに持っている contract そのものです。session が最後に読み込んで以降 file が変更されていた場合、write は conflict として拒否され、黙って上書きされたり自動的に retry されたりすることはありません。conflict message と reload が回復手段です。remote mode に local な write target はありません: まだ remote 対応のないコマンド（現時点では presence status を扱う `/state` と `/now`）は local file への書き込みではなく明確な error を報告します。

**client editor での編集。** `/edit` は選択した remote item だけを client 上の private な一時 `life.txt` copy に出力し、local mode と同じ `EDITOR`、`VISUAL`、または config の `editor` 設定で開きます。保存して editor を閉じると、一時 copy が正しい item をちょうど1件だけ含むことを検証し、通常の revision-checked `PUT /api/items/id/{id}` route へ送信します。`remote:<host>` label を filesystem path として使うことはなく、server path や credential が一時 file に入ることもありません。semantic な変更がなければ request は送信しません。editor を開いている間に server revision が変化した場合、PUT は retry なしで conflict となるため、reload 後に編集し直してください。offline cache view の表示中は editor 経由の write も拒否されます。

**Native Timeline（`/timeline`）。** `/timeline ID [since=..] [until=..] [event=..]` は remote mode でも同じように動作し、`lifetxt serve` の Web UI がすでに使っている既存の read-only `GET /api/native-timeline/{id}` route を再利用します。history record を client 側で parse・normalize することはありません。server 側の filesystem path や生の `life.txt` が local に必要になることも一切ありません。接続・認証の失敗は他の remote read と同じ connection UX で表示されます。offline cache view の表示中は Timeline の読み取りも無効です -- cached な item snapshot には Timeline を再構築できるだけの history evidence が含まれていないためです。

**自動 refresh。** 接続後、TUI は 1.5 秒ごとに軽量な `GET /api/revision` 呼び出し 1 回だけで server を poll します（全 item を再取得するより大幅に軽量です）。この revision が実際に変化した場合のみ、item 一覧全体を reload します。選択中の item が引き続き存在する限り、background reload をまたいで active view・選択・search/filter の状態は維持されます。`/reload` はいつでも手動 fallback として利用できます。これは意図的にシンプルな bounded polling であり、push protocol（SSE/WebSocket）ではありません。計測によって正当化されれば、将来的な最適化として追加される可能性があります。

**接続状態。** header には `remote:<host> as <user> (connected)` または `(disconnected)` が表示されます（password は表示されません）。接続の喪失・復旧は toast で通知されます。一時的な network 障害では、status word のみが変化し、直前まで表示していた view はそのまま残ります。startup 時の接続失敗は、local file への fallback ではなく、明確な error で終了します。

**複数 client での利用。** 同じ server に対する複数の `tui --remote-url` session（あるいは TUI・Web UI・CLI client の混在）は安全です。それぞれの authoritative な write は writer 自身が最後に知っている revision を伴うため、別の client の stale な edit は黙って上書きされることなく conflict として拒否され、commit された変更は 1 polling interval 以内に他の全 client から見えるようになります。

**offline read cache（`--remote-cache`）。** 既定では remote mode に offline cache はなく、接続障害が local data への fallback を引き起こすことはありません。`--remote-cache` を指定すると、bounded かつ read-only な last-known snapshot を opt-in できます。read に成功するたびに、取得した item と revision が `~/.cache/lifetxt/remote-tui/`（または `$LIFETXT_REMOTE_TUI_CACHE_DIR`）以下に、server URL と username をキーとして永続化されるため、異なる server や user のデータが混ざることはありません。後で接続不能になった場合、TUI は error のみを表示するのではなく、この cache された view を表示し、header には `cached, stale` と snapshot の経過時間が表示されます。この cache は:

- authoritative とは決して扱われず、2000 item を上限とします。
- credential、token、Authorization header を一切保存しません -- `GET /api/items` がすでに返している server 側で可視な item content のみです。
- OS がサポートする場合、owner-only の file permission で書き込まれます。
- cache が active view である間は、すべての mutation（create/edit/delete）を拒否します。cache された snapshot は server の revision-precondition contract を満たせないため、再度書き込む前に再接続して reload する必要があります。

`--remote-clear-cache` は、指定した `--remote-url`（および設定されていれば `--remote-user`）の cache を削除し、TUI を起動せずに終了します:

```sh
python -m lifetxt tui --remote-url https://lifetxt.example.internal --remote-cache
python -m lifetxt tui --remote-url https://lifetxt.example.internal --remote-clear-cache
```

**現時点の制限。** offline mutation queue はありません -- `--remote-cache` を有効にしていても、write には常に live な接続が必要です。1 回の semantic commit で多数の item にまたがる marked-row の一括編集は local のみ対応です。remote での編集は 1 item ずつ適用されます。presence status（`/state`、`/now`）にはまだ remote 相当がありません。この機能が置き換えるものではない、別の ticket 中心の remote client については、既存の dependency-free な Remote Safe Mode CLI/REPL である `lifetxt remote` を参照してください。

#### input bar

既定の `prompt` keymap では input bar が常に focus されています。plain text を入力すると
入力に追従して全 row を fuzzy filter します。substring 一致を scattered subsequence 一致より
高く評価し、一致文字を highlight します。field には重み付けがあり、
title の一致が id の一致より、id の一致が detail 値の一致より上位になります。`Enter` で filter を確定して bar を消去し、
`Esc` で bar を消去した後、さらに押すと有効な filter を解除します。

`/` を入力すると command palette が開きます。row と同じ fuzzy matcher で command を順位付けし、
usage と summary を表示し、`Tab` で選択中の候補を補完します。`Enter` は入力した command を実行し、
名前が完全一致でない場合は選択中の候補を実行するため、`/do` + `Enter` で `/done` が動きます。
未知の command は最も近い名前を提示して明示的に失敗します。

command 名の後に空白を入れると、palette はその command の**引数の値**の一覧に
切り替わり、`Tab` はそちらを補完します:

```txt
/state <TAB>     available busy focus meeting away commuting …
/timer <TAB>     start stop status cancel
/due tomo<TAB>   tomorrow
/project re<TAB> （ファイル内の "re" で始まる project）
/goto <TAB>      （ファイル内のレコード id）
```

選択肢が固定の command（`/view`、`/sort`、`/status`、`/mark`、`/timer`、
`/export`、`/theme`）は自身の語を提示します。その他は開いているファイルを読むため、
`/project`、`/context`、`/tag`、`/goto`、`/assign`、`/now`、`/state` は
ファイルに実在する project・context・tag・id・人名を提示します。文書化された
一覧にない独自の presence state も含まれます。`/due` は shorthand が受け付ける
日付語を提示します。`/search` や `/add` のように自由記述を取る command では
何も提示しません。

上下キーで候補を移動し、`Tab` で選択中のものを確定します。ここで得られる候補は
shell completion script・Web UI・MCP の `complete` tool と同一です。

#### command 一覧

**view と filter**

| command | 用途 |
| --- | --- |
| `/help [QUERY]` | 一覧の表示切り替え、または検索 (`/help timer`) |
| `/view all\|tasks\|agenda\|status\|next\|today\|notes\|raw-notes` | 表示する section を切り替え |
| `/next` | 未完了・blocked でない・someday でない次の行動を priority 順に表示 |
| `/today` | Daily Command Center を表示: now、attention、inbox、upcoming |
| `/search TEXT` | 全 row を fuzzy filter |
| `/project NAME` | `project:` で filter (値なしで解除) |
| `/context NAME` | `context:` で filter (値なしで解除) |
| `/tag NAME` | `tag:` で filter (先頭の `#` は省略可) |
| `/saved [NAME]` | saved view の一覧表示、または指定した view を active filter として適用 |
| `/area [NAME]` | area の一覧表示 (progress 付き)、または指定した area で row を filter |
| `/sort natural\|due\|priority\|title\|status` | 並び順を変更 |
| `/clear` | filter と mark をすべて解除 |
| `/goto ID` | 指定 id の行へ選択を移動 |
| `/mark toggle\|all\|none` | 一括操作用に row を mark |

**編集** — 以下は mark 済み row、mark がなければ選択行に適用されます。

| command | 用途 |
| --- | --- |
| `/done [now]` | task 系の row を完了して `done:` を記録。`now` で時刻も記録 |
| `/state STATE [TITLE] \| end` | 直前の status を閉じて presence を記録。`/state end` で閉じる |
| `/now [PERSON]` | 現在 open な presence status を表示 |
| `/status open\|active\|done\|dropped` | CLI と同じ alias で status を設定 |
| `/set KEY VALUE` | detail を設定。値を省略すると key を削除 |
| `/due DATE` | `today`、`tomorrow`、曜日、`+3d`、`-1w` で `due:` を設定 |
| `/assign USER` | `assignee:` を設定 |
| `/add TITLE` | write file に未完了 task を追記。記号 (`@ # ! ^`) を展開 |
| `/todo TASK` | todo.txt task 1件を明示的にPreview。`Enter`で確定、`Esc`で取消 |
| `/guided TITLE [key=value ...]` | `due=tomorrow`、`project=work`、`priority=A`、`tag=next`、`progress=40%` などの common field を案内形式で指定して作成 |
| `/guided_edit key=value [key=value ...]` | 選択中の項目を同じ canonical write path で common field 編集 |
| `/related [parent\|related\|ref] TITLE` | 選択中の行に関連する task を作成し、その `id:`/`project:` を prefill する（#770） |
| `/delete yes` | row を削除。`yes` がないと拒否 |
| `/edit` | 選択行を `$EDITOR` で開く |
| `/timer start\|stop\|status\|cancel` | 経過時間を計測し、stop 時に `elapsed:` を書き込む |
| `/undo` | このセッションの直前の書き込みを取り消す |

**出力と表示**

| command | 用途 |
| --- | --- |
| `/export md\|csv\|json [PATH]` | 現在表示中の row を file に書き出す |
| `/stats` | status / type / project 別の内訳を表示切り替え |
| `/detail` | inspector panel の表示切り替え |
| `/thread [ID]` | 選択中または指定 ID の明示的 lifecycle と派生 temporal context を inspector に表示 |
| `/timeline [ID] [since=..] [until=..] [event=..]` | 選択中または指定 ID の bounded Native Temporal Timeline を inspector に表示 |
| `/reload` | 全 file を即時読み直す |
| `/theme auto\|dark\|light\|mono` | 配色を即時変更 |
| `/limit N` | section ごとの保持 row 数 |
| `/window 12h` | 現在時刻を中心とした agenda window |
| `/quit` | TUI を終了 |

#### editor の指定

`/edit` (および `fzf --action edit`) は `EDITOR`、`VISUAL`、config の `editor` key の
順で editor を解決します。config key は、どちらの環境変数も通常設定されていない
Windows のために用意されています。

```powershell
$env:EDITOR = "code"                                               # 現在のセッションのみ
[Environment]::SetEnvironmentVariable("EDITOR", "code", "User")    # 永続化
```

```sh
export EDITOR=vim        # 永続化するには shell の profile に追記
```

```json
{ "editor": "code" }
```

config file は**カレントディレクトリ**の `.lifetxt.json` または `lifetxt.config.json`、
あるいは `$LIFETXT_CONFIG` が指す path です。global な config 置き場はないため、
`editor` key はそのディレクトリで `lifetxt` を実行したときだけ有効です。
どこからでも有効にしたい場合は `EDITOR` を使ってください。

`code -n` のように flag を含めて指定できます。実行 file は `PATH` から解決されます。
Windows では `code` が `.CMD` であり、名前だけでは起動できないためこれが必要です。
window を開く editor には wait flag を渡すため、`/edit` は file を閉じてから戻ります。

行番号は `vim`、`nvim`、`vi`、`nano`、`emacs`、`micro`、`gedit` には `+42` 形式で、
`helix`、VS Code とその派生、Sublime Text には `path:42` 形式で渡されます。
それ以外の editor には file path のみを渡します。
editor が未設定の場合は、実行すべき command を platform ごとに明示した error になります。

端末内 editor にも対応しています。TUI は editor を起動する前に端末を解放し、
終了時に画面を復元します。

command の短縮名: `/d` done、`/s` state、`/a` add、`/f` search、`/t` timer、
`/e` edit、`/u` undo、`/n` next、`/q` quit。完全一致の別名は fuzzy 順位より優先されます。

#### 編集の安全性

編集系 command はすべて 1 つの内部 mutation path を通ります。
書き込み前に対象 row をすべて検証するため、`id:` を持たない row を含む一括編集は
明示的に失敗し、一部だけが適用されることはありません。
対象 file は 1 つの undo entry として snapshot されるため、
`/delete` を含む一括操作も `/undo` 1 回で元に戻せます。

`id:` を持たない row は TUI から編集できません。先に `lifetxt ids --assign` を実行してください。

#### timer

`/timer start` は選択行の計測を開始し、`[ ]` の task を `[/]` に変更します。
`/timer status` は実行中の timer を表示し、`/timer stop` は経過分を既存の `elapsed:` に
加算して timer を終了、`/timer cancel` は `elapsed:` を書かずに破棄します。
state file は `lifetxt timer` と共有されるため、両者を通じて同時に動く timer は 1 つだけです。

#### export

`/export` は画面上の filter と並び順をそのまま反映して書き出します。
`/project work` → `/sort due` → `/export md report.md` でその view の報告書が作れます。
Markdown は section ごとの checkbox list、CSV は header 1 行 + record 1 行ずつ、
JSON は detail を含む row object を出力します。

#### row の上限

`tui.limit` (または `/limit N`) は section ごとの表示 row 数を制限します。
省略は必ず表示されます。section header に `TASKS 10/30` と表示され、
section 末尾に `... 20 more hidden by limit:10` の行が追加されます。

#### session 状態

view、sort、project / context / tag filter、inspector の表示状態、command 履歴は
終了時に `.cache/lifetxt/tui_session.json` に保存され、次回起動時に復元されます。
無効になった値は失敗せずに無視されます。
`tui.session_file` で保存先を変更でき、`tui.session` を `off` にすると無効化されます。

#### key 操作

既定の `prompt` keymap では、Up/Down で選択移動 (palette が開いている場合は候補移動)、
PageUp/PageDown で半ページ移動、Home/End で先頭・末尾へ移動、`Ctrl-T` で選択行の mark 切り替え、
`Ctrl-P` / `Ctrl-N` で入力履歴の呼び出し、`Ctrl-A` / `Ctrl-E` で入力の先頭・末尾へ移動、
`Ctrl-U` / `Ctrl-K` で cursor 前後の削除、`Ctrl-C` で traceback を出さずに終了します。

`--keymap vim` では navigation mode から開始します。`j` / `k` で移動、`g` / `G` で先頭・末尾、
`Space` で mark、`Enter` で inspector 切り替え、`Tab` で view 循環、
`d` / `e` / `u` / `r` で done / edit / undo / reload、`/` で filter 入力、`:` で command 入力、
`?` で help、`q` で終了します。
`/` と `:` は一度きりの入力で、`Enter` または `Esc` の後は navigation mode に戻るため、
すぐに `j` / `k` で移動できます。

help 表示中は `j` / `k` と PageUp/PageDown で 1 画面に収まらない一覧を scroll できます。

##### key binding のカスタマイズ

上記の `vim`/`arrows` navigation action（`move_up`、`move_down`、`first`、
`last`、`open`、`toggle_mark`、`done`、`search`、`command`、`reload`、
`help`、`quit`）は、選択中の keymap の上に重ねる形で `tui.bindings` から
それぞれ再割り当てできます：

```json
{
  "tui": {
    "keymap": "vim",
    "bindings": {
      "move_up": ["k"],
      "move_down": ["j"],
      "open": ["enter", "l"],
      "done": ["x"],
      "search": ["/"],
      "help": ["?"],
      "quit": ["q"]
    }
  }
}
```

値は 1 つの key 名、または複数の別名の配列で指定できます。指定しなかった
action は組み込み preset の key のままです。`?`（help 表示が閉じている
とき）は *実効* bindings を表示するため、customize した内容がドキュメントと
食い違うことはありません。`Ctrl-C`、page 移動、`e`/`u`（edit/undo）、
`Tab`（view 循環）、`Esc`/cancel はこの registry の対象外で常に動作するため、
custom map によって TUI が終了できなくなることはありません。同じ key が
2 つの action に割り当てられている場合、未知の action id、未対応の key 名は
TUI 起動前に明示的に拒否され、問題の内容が示されます。完全な契約と
`prompt` keymap（常に input bar に留まるため `tui.bindings` の overlay を
持ちません）の既定 key については
[config.md](config.md#設定可能な-tui-key-binding) を参照してください。

#### 表示

端末幅が 118 列以上ある場合、inspector は下部ではなく右側の pane として list の横に表示され、
狭い pane でも値が切れないよう 1 項目 1 行で表示されます。

`--theme auto|dark|light|mono` で配色、`--glyphs auto|unicode|ascii` で罫線文字を指定します。
`auto` は出力 encoding を判定し、端末が丸角罫線を表現できない場合は ASCII に fallback するため、
Windows の code page でも例外にならず安全に劣化します。
列幅は East Asian Width を考慮するため日本語 title でも整列が崩れず、
meta 列 (project、due、priority、そして最も広い端末幅でのみ表示される `progress:`) は
端末幅が狭くなると折り返さずに 1 列ずつ省略されます。`progress:` detail を持たない record は
その列に何も表示されません。row を選択して detail inspector（`s`）を開くと、他の detail と
同様に `progress:` の値も life.txt の行全体と一緒に表示されます。編集も他の detail と同じく
`e`（`$EDITOR` で開く）を使い、他の TUI での編集と同じ guarded / revision-checked な write path
を通ります。

既定値は config の `tui.theme`、`tui.keymap`、`tui.glyphs`、`tui.limit`、`tui.agenda_window`、
`tui.bindings`（上記参照）で設定できます。

filter と並び替えは cache された parse 結果に対して行われるため、
input bar への入力で file を読み直すことはありません。
再 parse は file が変更されたとき、書き込みの後、`/reload` のときだけ発生します。

入力 file が変更されると自動 reload します。`watchdog` が利用可能な場合は file event を使い、
未導入の場合は mtime を定期確認する fallback で動作します。
parse に失敗した file は終了せずに diagnostic 付きの error panel を表示するため、
file を修正すればそのまま復帰します。

### 13.2 `fzf`

`fzf` は通常の item filter を適用した後、`fzf` または `peco` で item を選択し、action を実行します。

```sh
python -m lifetxt fzf life.txt --open --type task --action done
python -m lifetxt fzf life.txt --project research --action show
python -m lifetxt fzf "projects/**/*.life.txt" --tool peco --action edit
```

| Option | 意味 |
|---|---|
| `--action done|edit|delete|show` | 選択 item に実行する action。省略時は prompt |
| `--tool fzf|peco` | 選択 tool。既定では `fzf`、次に `peco` を探索 |
| `--preview` / `--no-preview` | `fzf` preview の有効/無効 |
| `--print-query` | `fzf` の query 行だけを出力 |

`done` と `delete` は item ID を必要とします。必要なら先に `ids --assign` で ID を付与してください。
`delete` は source file、line、title を表示したうえで `DELETE` の入力を要求します。
`fzf` preview では source location、複数行 `body:`、生成された life.txt 行を表示します。

### 13.3 `timer`

`timer` は 1 つの running timer を JSON state file に保存し、停止時に合計時間を `elapsed:` として item に書き戻します。

```sh
python -m lifetxt timer start life.txt --id task_report
python -m lifetxt timer status life.txt
python -m lifetxt timer pause
python -m lifetxt timer resume
python -m lifetxt timer stop
python -m lifetxt timer summary life.txt --project research
```

| Subcommand | 意味 |
|---|---|
| `start path --id ID` | `id:ID` の item の計測を開始。`[ ]` は `[/]` に変更 |
| `pause` | item は変更せず、単一の running timer を一時停止 |
| `resume` | 一時停止中の timer を再開 |
| `stop [path] [--id ID]` | running timer を停止し `elapsed:` を更新 |
| `status [path ...]` | running timer と経過時間を表示 |
| `summary path ...` | `elapsed:` を item / project ごとに集計 |
| `cancel` | item を変更せず state file だけ削除 |

同時に動かせる timer は 1 つだけです。`pause` は累積分数を state file に保存し、
`stop` は timer が一時停止中でも累積合計を item に書き戻します。`elapsed:` は
`25m`、`1h`、`1h30m` のように記録されます。state file の既定値は
`~/.lifetxt_timer.json` で、config の `timer.state_file` で変更できます。

### 13.4 `stats`

`stats` は task 完了率、期限超過、habit streak、mood、project 別進捗を表示します。

```sh
python -m lifetxt stats life.txt
python -m lifetxt stats life.txt --from 2026-06-01 --to 2026-06-30
python -m lifetxt stats life.txt --project research --format json
python -m lifetxt stats life.txt --tag focus --assignee alice --format json
python -m lifetxt stats "projects/**/*.life.txt" --group weekly
python -m lifetxt stats life.txt --width 60
python -m lifetxt stats life.txt --progress-delta task_1 --from 2026-09-01 --to 2026-09-08
python -m lifetxt stats life.txt --progress-delta task_1 --from 2026-09-01 --to 2026-09-08 --format json
```

| Option | 意味 |
|---|---|
| `--from DATE` | 開始日。省略時は `--to` の 29 日前 |
| `--to DATE` | 終了日。省略時は今日 |
| `filter options` | `filter` と同じ item filter。status、type、project、tag、user、team、people、detail、text、time filter を含む |
| `--group daily|weekly|monthly` | mood trend の集計単位 |
| `--format text|json` | 出力形式 |
| `--width N` | 狭い terminal 向けの compact text 出力 |
| `--progress-delta ID` | 指定 item の date range 内の authoritative progress 差分を表示 |

`weekly` / `monthly` では task bucket ごとの done / total / overdue と、
bucket ごとの habit sparkline も表示します。

`--progress-delta ID` は `stats` を progress period-delta view に切り替えます。
各 inclusive date boundary 以前の最後の valid な `record:progress_event` を
選び、共有 `progress:` parser の normalized ratio 同士を減算します。そのため
`25% -> 40%` は `+15 pp`、`70% -> 55%` は clamp せず `-15 pp`、denominator
が変わる `3/10 -> 12/20` も `+30 pp` です。percentage/fraction が混在しても
同じ semantic で比較し、boundary の raw value は text/JSON の両方に残します。

start boundary は `--from` の local midnight、end boundary は `--to` の
inclusive end-of-day で、CLI が解決した timezone policy を使用します。boundary
上の event は含みます。authoritative chain が無い／invalid、または start
boundary を確定する event が無い場合、結果は `n/a` / `available:false` です。
現在値や、後の event の `before_progress` を baseline として推測しません。
JSON contract は
[`progress-delta-v1.schema.json`](../../dist/schemas/progress-delta-v1.schema.json)
に従います。

### 13.5 report / chart / batch / encryption

`review` は JSON、JSONL、Markdown、単体 HTML report を出力できます。

```sh
python -m lifetxt review life.txt --week --format html > weekly_review.html
```

`plot` は既定では terminal bar chart を表示します。`--format svg` は追加依存なし、
`--format png` は `matplotlib` がある場合に利用できます。

```sh
python -m lifetxt plot life.txt --chart deadlines --from 2026-06-01 --to 2026-06-30
python -m lifetxt plot life.txt --chart tasks --format svg -o tasks.svg
python -m lifetxt plot life.txt --chart habits --format png -o habits.png
```

`export-heatmap` は task / habit activity を SVG heatmap として出力します。

```sh
python -m lifetxt export-heatmap life.txt --from 2026-01-01 --to 2026-12-31 -o activity.svg
python -m lifetxt export-heatmap "projects/**/*.life.txt" --type habit --project research -o habits.svg
```

`batch` は複数ファイルに対して既存の `done` / `assign` 処理を反復実行します。

```sh
python -m lifetxt batch done "projects/**/*.life.txt" --id task_report
python -m lifetxt batch assign life.txt team_life.txt --text Review --to alice --dry-run
```

`encrypt` / `decrypt` は環境変数または UTF-8 text file から passphrase を読み取れます。

```sh
python -m lifetxt encrypt life.txt --field body --type journal --key-file .secrets/lifetxt.key
python -m lifetxt decrypt life.txt --field body --key-file .secrets/lifetxt.key
```

`inbox --fzf` は未分類 inbox item を `fzf` または `peco` に渡し、選択された行を出力します。

### 13.6 `git-hook`

`git-hook` は現在の repository に local Git hook を導入します。生成される `pre-commit`
hook は `lifetxt check` を実行し、`commit-msg` hook は利用可能な場合に完了 task の要約を commit message に追記します。

```sh
python -m lifetxt git-hook status
python -m lifetxt git-hook install --files life.txt examples/*.txt
python -m lifetxt git-hook uninstall
```

既存の非 lifetxt hook は `--force` なしでは上書きしません。検証だけが必要なら `--no-commit-msg` を指定します。

### 13.7 `completion`

`completion` は shell completion script を生成します。

```sh
python -m lifetxt completion bash
python -m lifetxt completion zsh -o ~/.zfunc/_lifetxt
python -m lifetxt completion fish -o ~/.config/fish/completions/lifetxt.fish
python -m lifetxt completion powershell -o $HOME\Documents\PowerShell\lifetxt-completion.ps1
python -m lifetxt completion install --shell bash
```

`completion install` は導入手順を表示するだけで、shell startup file は自動変更しません。

候補はすべて CLI 自身の argument parser から生成されるため、コマンドや flag を
追加すればその時点で補完に現れます。

**option は入力中のコマンドに限定されます。** `lifetxt check --<TAB>` は
プログラム全体の flag ではなく `check` が受け付ける 10 個だけを提示します:

```txt
lifetxt check --<TAB>
  --help --verify-files --no-files --format --warnings-as-errors
  --ignore --severity --code --category --config
```

**値も補完されます。** `--type`、`--format`、`--theme`、`--state` などの固定集合は
フォーマット定義に由来します。subcommand も補完され、`lifetxt timer <TAB>` は
`start stop status cancel` を提示します。

presence の state は flag の値としてだけでなく、`state`・`s`・`start` が取る
positional としても補完されます。実際に入力するのはこの形です:

```txt
lifetxt state <TAB>
  available busy focus meeting away commuting working offline sleeping
```

#### 自分のファイルからの候補

`state:` は自由記述であり、project・tag・id・人名は利用者固有のものなので、
組み込みの一覧では表現できません。生成された script は補助コマンドを呼び出して
現在のファイルを読みます:

```bash
python -m lifetxt completion values --kind state
python -m lifetxt completion values --kind project life.txt
```

| `--kind` | 候補 |
|---|---|
| `state` | 文書化された state に続けて、ファイル内の独自 state |
| `project`、`tag`、`id` | ファイル内に存在する値 |
| `person` | `person:`、`owner:`、`assignee:`、`attendee:`、`sender:`、`recipient:`、`user:` |
| `type`、`status` | フォーマット自身の集合。ファイル不要 |

path 省略時は config の `paths` を使います。shell は入力中にこれを実行するため、
決して fail-loud にはなりません。読めないファイルや存在しないファイルの場合は、
prompt を壊すエラーではなく組み込みの候補を返します。

そのため `state:hyperfocus` を使っているファイルでは次のようになります:

```txt
lifetxt state <TAB>
  available busy focus meeting away commuting working offline sleeping hyperfocus
```

PowerShell の注意点: `lifetxt check --<TAB>` は動作しません。PowerShell は単独の
`--` を「パラメータ終端」として扱い、completer を呼び出さないためです。
`lifetxt check --v<TAB>` のように 1 文字以上入力してください。

### 13.8 `deps`

`deps` は宣言済みまたは未解決の dependency chain を indented tree として表示します。
`agenda` や `health` と同じ blocker semantics を使い、`depends_on:` target は現在の
item を block し、`blocks:ID` を持つ item は target `ID` を block します。

```sh
python -m lifetxt deps life.txt
python -m lifetxt deps life.txt --blocked
python -m lifetxt deps life.txt --root task_report
python -m lifetxt deps life.txt --root task_report --format json --pretty
python -m lifetxt deps life.txt --root task_report --format mermaid --depth 2
python -m lifetxt deps life.txt --blocked --format dot
```

| Option | 意味 |
|---|---|
| `--blocked` | open blocker を持つ open item のみ表示 |
| `--root ID` | 1つの item ID から blocker chain を辿る |
| `--format text|json|mermaid|dot` | 出力形式 |
| `--depth N` | 表示する dependency depth の上限。`0` は root のみ |
| `--pretty` | JSON を整形して出力 |

### 13.9 `complete` と habit `done` ログ

`[x]` と `done:` だけで task を完了にすると、`repeat:` の周期情報が失われます。
次回の due instance は誰も記録せず、file 自体が唯一の完了履歴になってしまいます。
`complete` と、habit item 向けに拡張された `done` はこの問題を、新しい記法を
発明せずに既存の `repeat:`、`due:`/`do:`、`until:`、`done:` の上に構築して解決します。

**`complete`** は repeat 付き task（type は任意、多くは `T`）を対象にします。
現在の instance を `done:DATE` 付きで `[x]` にし、その直後に次回 due を持つ新しい
`[ ]` instance を追記します（Taskwarrior 方式）。

```sh
python -m lifetxt complete life.txt task_water_plants
python -m lifetxt complete life.txt --text "Water plants" --date 2026-07-08
python -m lifetxt complete life.txt task_water_plants --dry-run
```

次回 due は `repeat:` の周期をちょうど1つ分、anchor 日付から進めます。anchor は
item の detail key `repeat_base:due|done`（または config の
`defaults.repeat_base`、デフォルトは `due`）で選べます。

- `repeat_base:due` は item の現在の `due:`/`do:` から進めます。`due:` /
  `do:` が無い場合は開始日を推測せず fail-loud でエラーになります。
- `repeat_base:done` は完了日（today、または `--date`）から進めます。「実際に
  やった日から3か月後」のように、固定スケジュールより実施日基準が重要な task
  に向いています。

`until:` の上限を超える場合は、現在の instance を完了にした上で新しい
instance を作らず、series が終了したことを表示します。`BYDAY` の RRULE
（例: `RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR`）はまだ instance 生成に対応しておらず
fail-loud エラーになります。該当する場合は due を手動で編集してください。
`repeat:` を持たない item は `done` と全く同じ動作になります。新しい instance
には必ず新規生成した ID が割り当てられ（完了済み instance は元の ID を保持）、
`ids` が重複を報告することはありません。繰り返し完了によるファイル増加は
想定内の挙動なので、定期的に `archive` を実行して完了済み instance を作業
file から退避してください。

**habit `done` ログ**（`H` type item）は異なるアプローチを取ります。habit の
定義は常に開いた状態の1行のまま保ち、履歴だけが積み上がっていくべきだから
です。`H` item に対する `lifetxt done PATH ID [--date DATE] [--force]` は
`status:` を変更せず、既存の `done:` 値のリストに `done:DATE` を追記し
（他の繰り返し可能な detail key と同様の複数値リスト）、結果の streak を
表示します。

```sh
python -m lifetxt done life.txt habit_exercise
python -m lifetxt done life.txt habit_exercise --date 2026-06-01
```

同じ日付を2回記録しようとすると fail-loud エラーになります（`--force` で
意図的に上書き可能）。誤って2回実行しても streak が静かに水増しされることは
ありません。streak は蓄積された `done:` の日付から `stats.streak_days` で
計算されます。これは Web UI の heatmap や `stats --habits` と同じ関数なので、
すべての画面で一致します。habit 以外の `done` の動作は変わりません:
`done PATH ID [--date DATE]` は引き続き item を `[x]` にし `done:DATE`
（省略時は今日）を設定します。

### 13.10 `rrule`: 繰り返しルールの展開

`repeat:` は単純な cadence（`daily`、`weekly`）と iCalendar の RRULE
（`RRULE:FREQ=MONTHLY;BYDAY=1MO`）の両方を受け付けます。ルールの文字列だけでは
実際の日付が分かりにくいため、`rrule` は `agenda` や `complete` が使うのと同じ
具体的な日付に展開します。

ルールを直接展開する:

```bash
python -m lifetxt rrule "RRULE:FREQ=MONTHLY;BYDAY=1MO" --from 2026-07-01 --count 3
```

```txt
Every month on 1st Monday
  1  2026-07-06  Mon
  2  2026-08-03  Mon
  3  2026-09-07  Mon
```

item に設定済みのルールを展開する:

```bash
python -m lifetxt rrule --path life.txt --id standup --count 4
```

option:

| option | 意味 |
|---|---|
| `--path PATH`、`--id ID` | ルールを直接渡す代わりに既存 item の `repeat:` を読む |
| `--from DATE` | 起点。省略時は今日、または item の `due:`/`do:`/`from:` |
| `--after DATE`、`--before DATE` | 出力する期間を限定 |
| `--count N` | 出力する最大件数（既定 10） |
| `--format text\|json\|life` | 表形式、JSON、貼り付け可能な life.txt 行 |
| `--type KIND`、`--title TEXT` | `--format life` で使う type と title |

`--format life` はそのまま追記できるレコードを出力します。`complete` に頼らず
決まった件数だけ実体化したい場合に便利です:

```bash
python -m lifetxt rrule weekly --from 2026-07-06 --count 2 --format life \
  --type T --title Standup
```

```txt
[ ] T Standup due:2026-07-06
[ ] T Standup due:2026-07-13
```

対応している部分は `FREQ`、`INTERVAL`、`COUNT`、`UNTIL`、`BYDAY`（`1MO` や
`-1FR` のような序数付きも含む）、`BYMONTHDAY`（月末を表す `-1` などの負値も
含む）、`BYMONTH`、`WKST` です。対象外の部分は黙って無視せず stderr に報告します:

```txt
Ignoring unsupported RRULE part(s): BYSETPOS
```

日付のみの `UNTIL` はその日全体を含みます。`UNTIL=20260703` は 2026-07-03 を
含み、その日の 0 時で打ち切られることはありません。

#### `WKST`: 週の開始曜日

`WKST` は週の開始曜日を指定し、既定は月曜日です。`INTERVAL` が週を飛ばす場合、
ある日付がどの週に属するかが変わるため、結果が変化します。次の 2 つは `WKST`
だけが異なります（RFC 5545 §3.8.5.3 の例）:

```bash
python -m lifetxt rrule "RRULE:FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST=MO" \
  --from 1997-08-05
python -m lifetxt rrule "RRULE:FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST=SU" \
  --from 1997-08-05
```

```txt
WKST=MO  →  8月 5, 10, 19, 24 日
WKST=SU  →  8月 5, 17, 19, 31 日
```

`WKST=MO` では日曜日が週の最終日なので 8/10 は最初の対象週に含まれます。
`WKST=SU` では日曜日が週の開始日となるため 8/10 はスキップされる週に入り、
次の該当日は 8/17 になります。週の開始曜日は週内の並び順も決めるため、
上の例では日曜日が火曜日より先に現れます。

`--format json` では `week_start` として出力され、`describe` は結果が変わりうる
場合にのみ言及します:

```txt
Every 2 weeks on Sunday, Tuesday (weeks start Sunday)
```

`BYDAY` の序数（`2MO`）が意味を持つのは `FREQ=MONTHLY` と `FREQ=YEARLY` だけです。
週次・日次の展開では数値が無視されるため、`FREQ=WEEKLY;BYDAY=2MO` が黙って
「毎週月曜日」になることのないよう `check` が警告します。

### 13.11 `progress`

`lifetxt progress PATH [ID] --delta DELTA` は、既存の `progress:` 値を手で
書き換える代わりに、signed delta だけ増減します。`lifetxt progress PATH
[ID] --set VALUE`（#665）は代わりに `progress:` を、渡した representation
のまま直接 `VALUE` に置き換えます。`--delta` と `--set` は互いに排他的
です。どちらも共有の `progress:` parser/validator（fraction は
`0<=current<=total`、percentage は `0-100`）と、`done`/`complete` と同じ
guarded mutation path を再利用するため、revision/backup の扱いは同じです。

```sh
python -m lifetxt progress life.txt experiment_1 --delta +1
python -m lifetxt progress life.txt experiment_1 --delta=-1
python -m lifetxt progress life.txt task_1 --delta +10%
python -m lifetxt progress life.txt task_1 --delta=-15% --dry-run
python -m lifetxt progress life.txt task_1 --set 75%
python -m lifetxt progress life.txt experiment_1 --set 3/10
```

`progress:3/10` に `--delta +1` を適用すると `progress:4/10`
（denominator は保持されます）。`progress:40%` に `--delta +10%` を適用
すると `progress:50%` になります。**representation kind は勝手に変換され
ません**: fraction に `%` 付き delta を、percentage に数値だけの delta を
適用しようとすると、推測せず fail-loud エラーになります。負の delta は
`--delta=-N`（`=` 付き）で指定する必要があります —— `--delta -N` は
argparse に未知の flag として解釈されます。

有効範囲外の結果（`progress:14/10`、`progress:105%`、負の fraction
numerator）は書き込み前に拒否されます。`progress:` を持たない item に
`--delta` を使うと暗黙に `0%` とはみなされず拒否されます —— まず `--set`
で初期値を設定してください（例: `lifetxt progress PATH ID --set 0%`）。
`--set` 自体は既存の `progress:` の有無に関わらず動作します。加減算の
起点を必要としないためです。`ID` は一意な ID prefix を受け付けます
（[Short ID prefix による選択](#short-id-prefix-による選択)
参照）。`--line`/`--text` は `done` と同じ方法で item を選択します。
`--dry-run` は書き込まずに結果の値だけ表示します。

dry-run でない `progress` write では、対象に設定済みの stable ID key（通常
は `id:`）が必要です。command は exact-revision mutation 1 回の中で item
を更新し、`record:progress_event` Note を 1 件 append します。この append-only
record は変更前後の表記をそのまま保持し、operation（`set` / `delta`）、UTC
に正規化した timestamp、sequence、transaction ID、write 前に読んだ revision
の SHA-256 を記録します。変更前の値が無い場合は `before_missing:true` とし、
0 に置き換えません。

直接の text edit や generic write command は引き続き有効ですが event を作り
ません。そのため event chain が不完全になる場合があります。`lifetxt check`
は malformed record、sequence gap、値の不連続、逆行 timestamp、最新 event と
現在の item の不一致を `W231`-`W243` として報告します。この場合、consumer
は chain を authoritative として扱ってはいけません。この contract より前の
write は backfill しません。remote read では progress event に親 item の access
policy を適用します。

### 13.12 `clone`

`lifetxt clone PATH [ID]` は、既存の item を元に、identity や history を
コピーしない新規 item を作成します。既存の parsed representation と、
`quick` と同じ append/mutation contract を再利用するため、revision/backup
の扱いと ID 生成は同じです —— raw text copy ではありません。

```sh
lifetxt clone life.txt experiment_01
lifetxt clone life.txt experiment_01 --dry-run
```

元の item:

```text
[/] T "Experiment condition A" id:experiment_01 project:research
    priority:A progress:8/10
```

`clone` は次を追記します:

```text
[ ] T "Experiment condition A" project:research priority:A
```

**Copy policy**（field ごとではなく1箇所で定義）: 通常の metadata
（`project`、`tag`、`priority`、`context`、日付、その他下記に無い detail）
はそのままコピーされます。以下は clone にコピーされません:

- 元 item の ID（`id_key` が解決する key。重複 ID は workspace を破損させる
  ため、決して引き継ぎません）
- `source`、`uid`、`created`、`updated` —— 新しい item のものではなく、
  *元の* record の identity/system provenance
- `done` —— 完了 history
- `progress` —— 引き継がず完全に reset します。`0%` と暗黙に仮定すること
  もありません。これは `progress`（13.11）が使う missing-progress 原則と
  同じです

**Status** は通常の kind では open（`[ ]`）を default とします。これは
`assist` の interactive prompt が使うのと全く同じ kind-aware default を
再利用しています: `N`/`J`（note、journal）は `[N]`、`S`（presence
status）は結果の details に `to:` が残っているかどうかで `[/]` または
`[x]` になります。元の item は変更されません。`ids.auto` が有効な場合、
新しい item には `quick` と同じ方法で一意性が保証された新規 ID が割り
当てられます。無効な場合、新しい item は ID を全く持ちません —— どちら
の場合も `ids` が重複を報告することはありません。`ID` は一意な ID
prefix を受け付けます（[Short ID prefix による選択](#short-id-prefix-による選択)
参照）。`--line`/`--text` は `done` と同じ方法で元 item を選択します。
`--dry-run` は書き込まずに生成された item を表示します。

### 13.13 `reopen`

`lifetxt reopen PATH [ID]` は完了を取り消します: `done:` を削除し、`clone`
が新しい item に与えるのと全く同じ kind-aware な open/default status
（通常の kind は `[ ]`、`N`/`J` は `[N]`、`S` は `to:` が残っているかどうかで
`[/]` または `[x]`）に item を戻します。`done`/`complete`/`clone` と同じ
target resolver と guarded mutation path を再利用しており、別の
item-editing path ではありません。

```sh
python -m lifetxt reopen life.txt task_1
python -m lifetxt reopen life.txt task_1 --dry-run
```

`[x] T Task id:task_1 done:2026-09-01 project:home` を `reopen` すると、
`[ ] T Task id:task_1 project:home` になります —— `done:` だけが削除され、
他の detail はすべてそのまま保持されます。

既に open な item に対しては、エラーではなく確定的な no-op（exit `0`、
書き込みなし、"Already open" を表示）になります。Habit（`H`）は
completion を単一の completed state ではなく複数の `done:` 日付の history
として記録するため、`reopen` は habit を拒否し、代替手段
（特定の `done:` 日付を削除するための `assist --update`）を案内します。
`ID` は一意な ID prefix を受け付けます（[Short ID prefix による選択](#short-id-prefix-による選択)
参照）。`--line`/`--text` は `done` と同じ方法で item を選択します。
`--dry-run` は書き込まずに、結果の status と削除される detail を表示します。

### 13.14 `due`

`lifetxt due PATH ID DATE` は item の `due:` 値を設定・置換します。
`lifetxt due PATH ID --clear` は削除します。`ID` は必須の positional
です（`done`/`progress`/`clone` と異なり、`due` は `--line`/`--text` を
受け付けません。date 用の 2 つ目の optional positional を追加すると、
どちらの token が何を意味するか曖昧になるためです）。
`done`/`progress`/`clone` と同じ guarded mutation path を再利用するため、
revision/backup の扱いは同じであり、変更されるのは `due:` だけです ——
他の detail と item の status はすべてそのまま保持されます。

```sh
python -m lifetxt due life.txt task_1 2026-09-07
python -m lifetxt due life.txt task_1 tomorrow
python -m lifetxt due life.txt task_1 --clear
python -m lifetxt due life.txt task_1 2026-09-07 --dry-run
```

`DATE` は [§13.15](#1315-相対日付-shorthand) で説明する、範囲を限定した
相対日付 shorthand（`today`、`tomorrow`、`+3d` など）も受け付けます。
書き込み前に絶対日付へ解決されるため、file 内の `due:` は常に canonical
です。不正または認識できない日付は書き込み前に拒否されます。`due:` を
持たない item に対する `--clear` は確定的な no-op です（exit `0`、
書き込みなし）。`ID` は一意な ID prefix を受け付けます
（[Short ID prefix による選択](#short-id-prefix-による選択)
参照）。`--dry-run` は書き込まずに変更内容を表示します。

### 13.15 相対日付 shorthand

human-facing な日付を受け付けるいくつかのコマンドは、自分で
`YYYY-MM-DD` を入力する代わりに、範囲を限定した確定的な相対 token を
受け付けます: `today`、`tomorrow`、`yesterday`、曜日名（次の出現日）、
`next_曜日`、`next_week`、そして `+3d`、`-1w`、`+2m`、`+1y` のような
signed offset です。これは自然言語の日付 parser では **ありません** ——
`next monday` や `in two weeks` のような自由記述の表現は意図的に
サポートされておらず、推測せず actionable なエラーで失敗します。

```sh
python -m lifetxt due life.txt task_1 tomorrow
python -m lifetxt quick "Submit report" --due tomorrow
python -m lifetxt quick "Renew lease" --due +30d
```

**解決はこの CLI 入力境界でのみ行われます**。受け付ける全コマンドが
再利用する単一の shared resolver（`lifetxt.shorthand.resolve_date_token`）
が、`today`/`agenda`/`done` が自身の日付解決にすでに使っているのと同じ
workspace-aware な現在日付を使って解決します。`life.txt` に実際に
書き込まれる値は常に解決済みの canonical な絶対日付です ——
`due:tomorrow` ではなく `due:2026-09-09` —— そのため Format 1.0 自体には
新しい記法が一切追加されず、file の他の読み手（parser、`check`、Web
API、MCP）にはただの絶対日付として見えます。`quick`/`add` の
`--due`/`--do`/`--until` flag は `due`（13.14）が存在する前から既にこの
shorthand を解決していました。両者は今、それぞれ独立に日付を parse
するのではなく、全く同じ resolver を共有しています。明示的な
`YYYY-MM-DD` の値はそのまま変更されません。

## 14. alias

status alias:

| Alias | Status |
|---|---|
| `todo`, `open`, `not_completed`, `queued`, `scheduled` | `[ ]` |
| `progress`, `doing`, `in_progress`, `active`, `sending` | `[/]` |
| `done`, `complete`, `completed`, `sent`, `delivered` | `[x]` |
| `cancel`, `canceled`, `cancelled` | `[-]` |
| `defer`, `deferred`, `moved` | `[>]` |
| `pending`, `unknown` | `[?]` |
| `note`, `n` | `[N]` |
| `x`, `/`, `-`, `>`, `?` | 対応する記号 status |

type alias:

| Alias | Type |
|---|---|
| `task`, `todo` | `T` |
| `event`, `calendar` | `E` |
| `deadline`, `due` | `D` |
| `reminder`, `remind` | `R` |
| `habit`, `recurring` | `H` |
| `note`, `memo` | `N` |
| `status`, `presence`, `presence_status`, `state` | `S` |
| `message`, `msg`, `mail`, `notification` | `M` |
| `journal`, `diary`, `log`, `entry` | `J` |

## 15. 実用例

検査と変換:

```sh
python -m lifetxt check life.txt
python -m lifetxt to-json life.txt --pretty -o life.json
python -m lifetxt to-jsonl life.txt --open --type task -o open_tasks.jsonl
```

絞り込んだ life.txt ファイルを作成:

```sh
python -m lifetxt filter life.txt --open --type task -o open_tasks.life.txt
python -m lifetxt filter life.txt --after now --type event -o future_schedule.life.txt
python -m lifetxt filter life.txt --type status --person self -o my_status.life.txt
```

カレンダー予定を取り込む:

```sh
python -m lifetxt import-ics google_calendar.ics -o life.txt --append --tag google
```

秘密 iCalendar URL からカレンダー予定を同期する:

```sh
python -m lifetxt sync-ics --url-env LIFETXT_GOOGLE_CAL_ICS -o .generated/google_calendar.life.txt --cache-dir .cache/lifetxt --tag google
```

現在時刻付近の未完了 item を表示:

```sh
python -m lifetxt agenda life.txt --around now --window 2h --open
```

今日の未完了 task を表示:

```sh
python -m lifetxt agenda life.txt --from 2026-06-06 --to 2026-06-06 --open --type task
```

チームの現在状態を表示:

```sh
python -m lifetxt status life.txt --active
```

ブラウザGUIを起動:

```sh
pip install -r requirements-web.txt
python -m lifetxt serve life.txt
```

## 16. `tour`、`init`、`doctor`

これらは新規ユーザー向けの推奨エントリーポイントです。`tour` は
何も必要とせず、`init` は自分の workspace を作成し、`doctor` は
それを確認します。

### 16.0 `tour`

config 不要、依存 package 不要の zero-config な first-run デモです。
`T`、`E`、`N` をカバーする小さな組み込み Beginner Profile サンプルを
完全にメモリ上で構築し、`lifetxt today` と同じ `command_center`
（"today"）エンジンに通してから両方を表示します。`life.txt`、config、
ネットワークアクセス、既存の workspace のいずれも不要で、
ディスクへの書き込みは一切行いません。

```sh
python -m lifetxt tour
python -m lifetxt tour --format json
```

| Option | 意味 |
|---|---|
| `--format {text,json}` | 出力 format。既定値は `text` |
| `-o`, `--output FILE` | 標準出力ではなくファイルに書き込む |

サンプルの日付は今日の日付を基準にしているため、derive されたセクションには
実際に今日が期限のタスクが表示されます。翌日に再実行すると、同じサンプルで
異なる日が表示されます。最後のセクションには具体的な次のステップ
（`init`、`add`、`today`）が示されます。

```sh
python -m lifetxt init
python -m lifetxt init --yes
python -m lifetxt doctor
```

`init` は starter life.txt と対応する `.lifetxt.json` を作成します。

| Option | 意味 |
|---|---|
| `--file PATH` | 作成する life.txt file。省略時は `life.txt` |
| `--config-output PATH` | 作成する config file。省略時は `.lifetxt.json` |
| `--force` | 確認なしで既存 file を上書き |
| `--name NAME` | 自分の名前。`#! self:` と `defaults.person` に書き込まれる |
| `--timezone TZ` | timezone。`#! timezone:` と `defaults.timezone` に書き込まれる |
| `--project NAME` | default project。`#! project:` と `defaults.project` に書き込まれる |
| `--preset {minimal,personal,student,work,research}` | starter section skeleton。省略時は `minimal`（従来通りの単一タスクのみの starter）|
| `--yes` | すべて既定値 (`self`、`UTC`、project なし、`minimal` preset) で非対話実行。`--force` と併用した場合の上書き確認プロンプトも省略される。script や CI 向け |

`--yes` を付けない場合、`init` は名前・timezone・default project・starter
preset を尋ね、既存の `life.txt` や config file を上書きする前に確認します
(`--force` 指定時を除く)。`--yes` を付けるとこれらのプロンプトはすべて
スキップされ、`--name`/`--timezone`/`--project`/`--preset` で指定されなかった
値は組み込みの既定値になります。

`--preset` は同じ starter task の周りに `# Section` という comment 見出しの
小さな skeleton を追加するだけです -- 新しい Format 構文も、架空の sample
data も、preset ごとの別 parser/writer も追加しません。

```sh
python -m lifetxt init --preset student
python -m lifetxt init --preset research --yes
```

| Preset | Section |
|---|---|
| `minimal`（既定）| なし -- starter task のみ。`init` の従来の出力と同じ |
| `personal` | Tasks, Notes |
| `student` | Tasks, Classes / Events, Deadlines, Notes |
| `work` | Tasks, Meetings, Projects, Notes |
| `research` | Tasks, Meetings, Experiments, Research Notes |

`doctor` は pass/warn/fail の check を表示し、file は一切変更しません。

| Check | 検査内容 |
|---|---|
| `python` | Python 3.10+ (未満は FAIL) |
| `system` | lifetxt version、Python の詳細 version、OS/platform (情報表示) |
| `update` | `--check-update` 使用時のみ: 新しい GitHub release/tag があるか (あれば WARN、check 自体の失敗も WARN) |
| `life.txt` | 設定または既定の life.txt file が存在し読み取り可能か |
| `config` | `.lifetxt.json` (または `--config` の path) が存在するか (無ければ WARN) |
| `disk` | life.txt file のある volume の空き容量 (100 MiB 未満で WARN) |
| `fzf`, `peco` | optional selector tool が `PATH` にあるか (無ければ WARN) |
| `fastapi`, `uvicorn`, `httpx2`, `textual`, `watchdog`, `jsonschema`, `matplotlib`, `cryptography` | optional Python package が導入済みか (無ければ WARN)。`doctor --workspace-safety` と同じ package set |
| `check` | life.txt file を解析し error/warning 件数を報告 |
| `ids` | `id:` が無い item を報告 |

`doctor` は `FAIL` レベルの check がある場合のみ非ゼロで終了します
(Python version が古い、または file が存在しない/読み取れない場合)。
optional dependency の不足は `WARN` であり、終了コードには影響しません。
機械可読な出力には `--format json` を使用してください。

`--check-update` を付けると `update-check` と同じロジックを使う `update` 行
が追加されます (既定では無効なので、通常の `doctor` は network access を
必要としません)。

```sh
python -m lifetxt doctor --check-update
python -m lifetxt doctor --check-update --repo your-github-username/your-fork
```

新しい release/tag があっても、optional dependency 不足と同様に `WARN`
であり `doctor` の終了コードには影響しません。check 中の network / API
の失敗も `doctor` 全体を失敗させず `WARN` (`Could not check for updates:
...`) として報告されます。`--update-timeout SECONDS` (既定 `5`) でこの
check の上限時間を設定できます。

`update-check` は実行中の version と、repository の最新の GitHub Release
(未公開なら最新の tag) を比較します。既定の repository はこの project 自身
(`Eruhitsuji/lifetxt`) です。fork では `update.repository`
([config.md](config.md#update-check) 参照) を設定するか `--repo` を渡して、
upstream ではなく fork 自身の release と比較してください。

```sh
python -m lifetxt update-check
python -m lifetxt update-check --format json
python -m lifetxt update-check --repo your-github-username/your-fork
```

公開 GitHub API への読み取り専用リクエストのみを行い、何もインストール・
変更しません。`status` の値: `up_to_date`、`update_available`、
`ahead_of_latest` (実行中の version が最新公開 version より新しい)、
`no_release_found` (repository にまだ Release も tag も無い)、
`unparseable` (release/tag 名を version として解釈できなかった)。
network timeout を変更するには `--timeout SECONDS` を使用します
(既定値 `10`)。

`update` は実行中の install 自身の git checkout を fast-forward します。
lifetxt には PyPI 配布が無いため、更新は git で行います。**lifetxt が
git cloneからeditableでインストールされている場合のみ動作します**
(`python -m pip install -e .`。[readme.mdのDevelopment environment
セクション](../../readme.md#development-environment)を参照)。editable
ではない通常の`pip install .`（getting startedの既定のinstall方法。
[readme.md](../../readme.md)を参照）にはgit checkoutが紐づいていないため、
`update`は適用できません — その場合は新しいcheckoutまたはartifactから
再インストールしてください。既定では dry-run です。

```sh
python -m lifetxt update
python -m lifetxt update --yes
python -m lifetxt update --ref main --yes
python -m lifetxt update --repo your-github-username/your-fork --yes
```

`--yes` を付けない場合、`update` は (git remote に対して読み取り専用の)
fetch のみ行い、実際に何が変わるか — 現在の commit・目標の commit・解決
された ref、そして (text 出力では) 適用予定の commit を最新から最大20件、
1行ずつ表示し、残りがあれば件数も報告します — を working tree に触れずに
報告します。実際に適用するには `--yes` が必須です。`--format json` では
同じ内容が `commits` 配列と `commit_count` として含まれます。commit 一覧
の取得に失敗しても update 自体は止まりません — その場合は空の一覧のまま
fast-forward の予定を報告します。安全策 (すべて推測ではなく明確な失敗として現れます):

- 実行中の install が git working tree の中に無い場合は拒否します。
- working tree に (tracked / untracked を問わず) 未コミットの変更が
  1つでもある場合は拒否します (`git status --porcelain` が空である
  必要があります)。まずコミット・stash・破棄してください。
- `HEAD` が detached の場合は拒否します。先に branch を checkout して
  ください。
- 実行するのは `git fetch` と `git merge --ff-only` のみです。reset・
  rebase・force-push・履歴の書き換えは一切行いません。fast-forward
  できない場合は強制せず拒否します。
- 更新後に `pip install` などの build 手順を自動実行することはありません。
  依存関係が変わっていた場合は `pip install -e .` (または使用している
  extras) を自分で再実行してください -- 変更を適用した際は `update` が
  その旨を案内します。

`--ref` を指定しない場合、`update` は `update-check` と同じ方法で
target を解決します (最新公開 Release、無ければ tag。`--repo`/
`update.repository` はこの照会先の repository のみを変更します)。
実際の `git fetch` は常に既存のローカル git remote (既定は `origin`、
`--remote NAME` で変更可) を通じて行われます — `--repo` は問い合わせる
ref の名前を選ぶだけで、fetch 元の URL を変えることはありません。

### 16.1 `help`

段階的開示・目的ベース・機械可読な help コマンドです。`tour` (サンプル
workspace を使った体験型の導線) や `--help` (網羅的な flag reference) とは
役割が異なり、「何を実行すべきか」に答えます:

```sh
python -m lifetxt help
python -m lifetxt help beginner
python -m lifetxt help daily
python -m lifetxt help power
python -m lifetxt help ai
python -m lifetxt help admin
python -m lifetxt help add
python -m lifetxt help add --json
```

| 形式 | 表示内容 |
|---|---|
| `help` (引数なし) | "Start here" の最小ループ、各 audience のガイド付きパス、[§1.1](#11-コマンドカテゴリとガイド付きパス) と同じカテゴリ索引 |
| `help beginner\|daily\|power\|ai\|admin` | その audience 向けの短い順序付きコマンドフローと、各手順のコピー可能な例 |
| `help NAME` | そのコマンドのカテゴリ、alias、コピー可能な例、related commands、read-only/destructive の分類。`NAME` には alias (`add`、`q`、`d`、`s`、`a`、`f`) も使えます |
| `help diagnostic` | この catalog が文書化している diagnostic code 全体を、1 code 1行で簡潔に一覧表示します |
| `help diagnostic CODE` | 1つの diagnostic code のカテゴリ・severity・意味・remediation・valid/invalid な例を表示します（例: `help diagnostic E003`） |
| `--json` (または `--format json`) | 同じ情報を text ではなく構造化 JSON で出力します。引数なしは `lifetxt-help-catalog-v1`、audience 指定は `lifetxt-help-audience-v1`、コマンド指定は `lifetxt-help-command-v1` (`arguments`/`options`/`examples` を追加)、code なしの `diagnostic` は `lifetxt-diagnostic-catalog-v1`、`diagnostic CODE` は `lifetxt-diagnostic-explain-v1` |
| `-o`, `--output FILE` | stdout の代わりに file へ書き込みます |

`help` は life.txt・config・workspace のいずれも読み取りません。出力は
lifetxt の version ごとに固定なので、data access の無い script や AI
client から呼び出しても安全です。JSON 出力の `read_only`/`destructive`
はあくまで目安の分類であり、強制される権限境界ではありません — 信頼でき
ない AI client に対する実際の権限境界は MCP の `--profile
read|assist|full` ([ai-integration.md](ai-integration.md) 参照) です。
未知のコマンド名や audience を指定すると、既知の audience 名を示した
うえで明示的に失敗します (exit 1)。

`help diagnostic CODE` は、stable diagnostic code のうち Beginner Profile
利用者が遭遇しやすい、明示的に選定された bounded な subset
（`E001`-`E005`、`E010`、`W101`-`W103`、`W106`、`W207`、`W213`、`W225`）
のみを文書化します。system に存在する全 code ではありません。
`code`・`category`・`severity` は `check --format json`（[§3](#3-check)
参照）が既に公開している locale-independent な machine identity と
同じもので、人間向けの `summary` text のみが現時点で localize
されています。`remediation` は、その diagnostic 自身の `hint` field が
既に持つ text がある場合はそれを再利用するため、その `hint` field が
英語のままの diagnostic については `remediation` も英語のままです。
未知の code を指定すると、最も近い code を勝手に推測することなく、
既知の code 一覧を示したうえで明示的に失敗します (exit 1)。

## 17. `encrypt` と `decrypt`

標準ライブラリのみを使った field 単位の暗号化 (journal の body、message の
本文など機密性の高い値向け)。追加 dependency は不要です。

```sh
LIFETXT_KEY="correct horse battery staple" python -m lifetxt encrypt life.txt --field body --type J
LIFETXT_KEY="correct horse battery staple" python -m lifetxt decrypt life.txt --field body
```

**アルゴリズム。** 値は in-place で `enc:XSK:BASE64` の形式にタグ付けされます
(例: `body:"enc:XSK:AbCd..."`)。XSK ("XOR stream cipher, keyed") は
PBKDF2-HMAC-SHA256 (100,000 iteration) と値ごとにランダムな 16 byte の
salt から 32 byte の key を導出し、SHA-256 の繰り返し
(`SHA256(key ‖ counter)`) で keystream を生成して UTF-8 平文と XOR します。
`salt ‖ ciphertext` に対する HMAC-SHA256 (同じ導出 key を使用) を先頭に
付与して整合性を保証しており、MAC が一致しない値は `decrypt` が復号を
拒否します ("wrong passphrase or tampered data")。そのため passphrase の
typo は文字化けではなく明確なエラーになります。これは `hashlib`/`hmac`/
`secrets` のみで組んだ独自実装であり、リポジトリを信頼している前提での
私的な journal など「カジュアルにローカルの秘密を隠す」用途には十分ですが、
監査は受けておらず、レビュー済みの暗号 library の代替にはなりません。

**Passphrase の強度。** key は passphrase のみから導出されるため、
passphrase の強度がデータを守る唯一の要素です。辞書に載っている単語では
なく、長く一意な passphrase (複数単語のフレーズや password manager の
出力) を使ってください。passphrase 自体を repository に commit しては
いけません。

**Key の管理方法。**

| 方法 | Flag | 備考 |
|---|---|---|
| 環境変数 | `--key-env NAME` (既定 `LIFETXT_KEY`) | ローカル shell や CI の secret に便利。shell の history に残さないよう注意 |
| Key file | `--key-file PATH` | `--key-env` より優先。file は repository の外に置くか `.gitignore` に追加する |

**Rotation workflow。** passphrase を rotate するには、影響するすべての
file を古い passphrase で `decrypt` し、新しい passphrase で再度
`encrypt` してから古い passphrase を破棄します。in-place の re-key
操作は無いため、rotation 中は両方の passphrase が必要です。

**部分的に暗号化された file の check。** `check` と `filter` は
`enc:XSK:...` の値を不透明な文字列として扱い、復号を試みません。
そのため暗号化済みの値と平文の値が混在する file でも、構文検証や他 field
による filter は通常どおり動作します。暗号化された field の平文内容で
filter するには、事前に復号する必要があります。

**Upgrade path。** optional package の `cryptography` が導入されていれば
(`pip install cryptography`)、組み込みの XSK 方式の代わりに標準的で
レビュー済みの AES-GCM 実装を検討してください。`doctor` は
`cryptography` の有無を報告します。ただし `encrypt`/`decrypt` は現時点で
自動検出して使用することはありません — これは今後の方向性であり、
現在の挙動ではありません。

Current encryption and watch additions:

```sh
python -m lifetxt batch tag-rename "projects/**/*.life.txt" --old inbox --new triage --dry-run
python -m lifetxt batch tag-merge team.life.txt archive.life.txt --old urgent_old --new urgent
python -m lifetxt batch migrate "projects/**/*.life.txt" --migration normalize-status --backup
python -m lifetxt watch life.txt --run agenda --timestamp
python -m lifetxt watch life.txt --run "agenda --around now --window 2h" --notify
python -m lifetxt encrypt life.txt --field body --algorithm aesgcm --key-file .secrets/lifetxt.key
```

`batch` now supports `done`, `assign`, `tag-rename`, `tag-merge`, and
`migrate`. `watch --timestamp` prints run headers, and `watch --notify`
notifies when the child command exit status changes. `encrypt --algorithm
aesgcm` uses the optional `cryptography` package and writes `enc:GCM:` values;
`decrypt` auto-detects both `enc:XSK:` and `enc:GCM:`.

## 18. `share`、`digest`、`template`

### `share`

server を起動せずに、filter した item・bar chart・table をまとめた
自己完結型の HTML または Markdown report を出力します。

```sh
python -m lifetxt share life.txt --open --type task -o open_tasks.html
python -m lifetxt share life.txt --week --format markdown -o weekly.md
python -m lifetxt share life.txt --project research --title "Research report"
```

`share` は `filter`/`agenda` と同じ filter option (2章参照) に加え、
以下を受け付けます。

| Option | 意味 |
|---|---|
| `--week` | report の見出しに現在の ISO week (月曜日〜今日) を表示 |
| `--month YYYY-MM` | report の見出しに特定の calendar month を表示 |
| `--format html\|markdown` | 出力形式。省略時は `html` |
| `-o, --output PATH` | 出力先 file。省略時は `share.html` または `share.md` |
| `--title TEXT` | report title。省略時は "lifetxt share report" |

`--week`/`--month` は report 見出しの表示のみを変更します。日付で
含める item を絞り込みたい場合は `--after`/`--before` を併用してください。
HTML 出力は外部依存が無く (inline CSS、inline SVG chart)、ブラウザで
直接開いたり email に添付したりできます。

### `digest`

`review` 相当の期間サマリーを Slack、email、または local file へ配信します。

```sh
python -m lifetxt digest life.txt --week --format slack-webhook --url-env SLACK_WEBHOOK_URL
python -m lifetxt digest life.txt --month 2026-06 --format email --to team@example.com
python -m lifetxt digest life.txt --week --format file --path digest-log.md
```

| Option | 意味 |
|---|---|
| `--week` / `--month YYYY-MM` | `review` と同じ期間選択 |
| `--project NAME` | 特定 project に限定 |
| `--format slack-webhook\|email\|file` | 配信 channel (必須) |
| `--url-env ENVVAR` | Slack incoming webhook URL を格納した環境変数 (`slack-webhook`) |
| `--to ADDRESS` | 送信先 email address (`email`) |
| `--smtp-host-env`, `--smtp-user-env`, `--smtp-pass-env` | SMTP host/username/password を格納した環境変数 (`email`)。既定は `LIFETXT_SMTP_HOST`/`_USER`/`_PASS` |
| `--smtp-port PORT` | 明示的な SMTP port (`email`)。例: STARTTLS の `587`。省略すると既存の既定 port を維持 |
| `--path PATH` | Markdown を追記する local file (`file`) |
| `--report NAME` | 組み込みの review summary の代わりに、設定済み `lifetxt report` profile を message source として使う（この場合 `--week`/`--month`/`--project` は無視される） |
| `--date YYYY-MM-DD` | `--report` 指定時: 今日ではなくこの日付を含む period を生成 |
| `--previous` | `--report` 指定時: 直近に完了した period を生成 |
| `--dry-run` | message を組み立てて表示するのみで、network request も書き込みも行わない |

各 channel は、network request や書き込みを行う **前に** 必要な環境変数
(または `--to`/`--path`) を検証します。そのため secret が不足している
場合は配信途中でなく即座に明確なエラーで失敗します。明示的な `--smtp-port`
も同様に、`--dry-run` の有無にかかわらず接続前に（1〜65535 の整数として）
検証されます。
`lifetxt report list|preview|run|send|validate|inspect` と Report v2 の
`sections`/`format`/`audience`/`compare`/`scope`/`email` の完全な契約については
[reports.md](reports.md) を参照してください。

### `template`

config `templates` に定義した再利用可能な named item template を
list / apply します。

```sh
python -m lifetxt template list
python -m lifetxt template apply weekly_review --append life.txt
python -m lifetxt template apply weekly_review --append life.txt --dry-run
```

`.lifetxt.json` で template を定義します。

```json
{
  "templates": {
    "weekly_review": {
      "lines": [
        "[ ] T Weekly_Review due:{next_monday} project:reflection",
        "[ ] T Plan_Next_Week due:{next_monday} project:reflection"
      ]
    }
  }
}
```

日付 placeholder は template 定義時ではなく apply 実行時に解決されます:
`{today}`、`{next_monday}` (直近の未来の月曜日)、`{next_week}`
(今日 + 7日)。`H` habit と異なり、template の内容は自動で
再スケジュールされません — `apply` を再実行すると、新しく解決された
日付で同じ行がもう一度追記されます。

## 19. 最近追加されたコマンド範囲

この節は英語版の追加内容に合わせた要約です。既存のコマンド表や TUI のキー表は、実装から生成されるテスト対象なのでここでは編集しません。

- `remote` 系のコマンドは、チケット作成、read-only クライアント操作、Remote Safe Mode、添付ファイルの分離保存を扱います。安全な書き込みの詳細は `remote-ticket-writes.md` と `delegated-remote-attachments-and-recovery.md` を参照してください。
- `update-check` と `doctor --check-update` は、ローカルの実行版と GitHub release/tag の比較を行います。fork で運用する場合は `update.repository` または `--repo OWNER/NAME` で比較先を明示します。
- `project archive --dry-run --emit-plan` は移動計画だけを出力し、`project archive --apply-plan` は同じ計画を検証して適用します。workspace 外への移動、重複 destination、古い計画は拒否されます。
- `maintenance plan NAME --emit-plan PATH` は、`project archive --dry-run --emit-plan` に対する薄い orchestration です。同じ project-archive の選択ポリシーと `archive-plan-v1` の書式を再利用し、なぜ maintenance が要求されたか、どの選択ポリシーが使われたか、候補件数とブロック理由、そしてどの workspace ファイルも変更されていないことを報告します。生成された plan の適用は、既存の `project archive --apply-plan` のみが行います。詳細は英語版 [projects.md](../en/projects.md) を参照してください。
- `--version` は CLI の実行版確認に使います。release gate や baseline 記録では、この値と `doctor --check-update` の結果を併記します。
- 共通オプションのうち、入力ファイル、workspace、設定ファイル、出力形式に関わる指定は、設定解決順序と同じ優先順位で評価されます。詳細は `config.md` と `release-baselines.md` を参照してください。
- `vm run PATH --entry ID` は、`value:` / `op:` / `var:` / `next:` / `zero:` / `nonzero:` という既存の custom key を 2-counter Minsky machine として解釈する、opt-in のチューリング完全実行モデルです。`check` を含む他のどのコマンドも VM record を実行しません。詳細は [vm.md](vm.md) を参照してください。
- `ticket`（development ticket: 新規作成、list、表示、編集、状態遷移、links）は英語版 [tickets.md](tickets.md) で詳しく説明しています。同様に `server-init`（本番 Ubuntu Server bootstrap の plan-first コマンド）、`server-update`（systemd 管理 install の guarded な本番更新）、`server-report`（稼働中 deployment への scheduled report job の plan/install/remove）はいずれも既定で dry-run、`--yes` で適用する安全設計です。詳細は英語版 [cli.md](../en/cli.md) の該当節を参照してください。
- `python -m lifetxt help` は、コマンドをカテゴリ別に整理した索引、beginner/daily/power/ai/admin のガイド付きパス、そして `--json` による機械可読な capability catalog を提供します ([§1.1](#11-コマンドカテゴリとガイド付きパス) 参照)。既存コマンドの名前・alias・引数・終了コードは変更されません。
- `export` は `to-json` / `to-jsonl` / `to-csv` / `share --format markdown` を束ねる統一 export エントリポイントで、既存の serializer をそのまま呼び出すだけの routing-only dispatcher です。`--format life` は native life.txt を round-trip するための first-class フォーマットで、対応する `import ... --preset life`（`*.life.txt` 拡張子から自動推論）は書き込み前に既存パーサーで検証します。`--format sqlite` / `--format lifetxtz` は、それぞれ `lifetxt-sqlite-v1`（外部 SQL ツールで参照可能な relational interchange）と `lifetxtz-v1`（stdlib `zipfile` による compressed native archive、SHA-256 integrity 検証つき）という versioned な contract に従います。いずれも plain life.txt を置き換える authoritative store ではありません。詳細は英語版 [cli.md](../en/cli.md) の該当節を参照してください。

## 通常のメモ

[CLI・Web・Planner・TUI・MCPで共通の通常メモを利用する](ordinary-notes.md)。


書き込み可能なnon-loopback Web配置にはHTTPSまたは認証付き暗号化トンネルが必要です。
Bearer認証や`--insecure-public`は通信を暗号化しません。`serve`/`web`はUvicornのproxy処理を
無効化して直接接続元を保持するため、TLS proxyには既存の`remote.trusted_proxies`を設定します。
配置・upgrade手順は[Web通信のセキュリティ](web-transport-security.md)を参照してください。

### 人間向け手順定義（`procedure`）

読み取り専用の`procedure show FILE --id ROOT`と`procedure graph FILE --id ROOT --format text|mermaid|dot`でopt-in手順を検証・表示できます。例・上限・診断は[人間向け手順書](procedure-guidance.md)を参照してください。`procedure run start|show|next|choose|pause|resume|finish|abandon`で、別のCAS/eventログを使った人間向け案内も利用できます。必須のrevision/actor/request/step前提はguideを参照してください。

### 構築モードの計画表示

`lifetxt server-profile` は既定で簡単ローカルの計画を表示します。構築やサービス操作は行いません。

```sh
lifetxt server-profile
lifetxt server-profile --mode dedicated-ubuntu --server-config server.json --format json
```

専用 Ubuntu では既存の `server-init` 設定を検証し、作成・同一・競合する成果物の件数を表示します。設定不足、競合、未対応の `cloud-vm` / `team` は非ゼロで終了します。設定値や生成内容は表示しません。

簡単ローカルの実際の起動はリポジトリから `python3 scripts/local_server.py` を実行してください。ローカルバックアップは同一 PC のスナップショットです。VPN、HTTPS、遠隔バックアップ、メール、ICS の自動設定やデータ移行は行いません。専用構築の適用は別途 `server-init` の手順を確認してください。

### 構築オプションの選択

`server-profile` は選択肢と前提条件を表示します。選択内容は案内用で、サーバー設定には反映されません。

```sh
lifetxt server-profile --mode dedicated-ubuntu --server-config server.json \
  --access vpn-https --proxy nginx --backup drive --backup s3 \
  --enable email-notify --enable ics-sync --format json
```

`--access` と `--proxy` は各一つを選択します。複数の保存先やサービスは `--backup` と `--enable` を繰り返してください。既定は loopback のみです。簡単ローカルでは外部 Web 接続とプロキシを拒否します。公開 HTTPS には明示的なセキュリティ承認が必要です。現行 server-init は単一 remote と単一 ICS に対応しています。メール watcher の管理と複数転送には別実装が必要です。[設計案](../deployment/option-follow-up-design.md)も参照してください。

### バックアップ保存先の事前検証

`server-profile --backup-plan PATH` は JSON の `backup_schedule` をオフラインで検証します。

```sh
lifetxt server-profile --backup-plan server.json --format json
```

旧形式の `remote` と提案形式の `remotes` を検証できます。複数形式の各項目は `name`、`backend: "rclone"`、`target_env` を指定します。環境変数名は英大文字・数字・アンダースコアを使用し、先頭は英大文字またはアンダースコアです。識別名は小文字英字から始まる英小文字・数字・`_`・`-` の最大64文字です。

検証は環境変数の値や接続先を読み取りません。結果に設定値やファイル名を表示しません。新形式は計画案であり、現時点の `server-init` は複数転送を生成しません。検証成功は遠隔接続や復元の成功を保証しません。


## 外部サービス連携

[外部連携のローカルプレビュー](integrations.md) を参照してください。
