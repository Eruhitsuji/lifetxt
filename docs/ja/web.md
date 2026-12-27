# life.txt Web API / GUI

[English](../en/web.md) · [ドキュメント索引](readme.md)

[Web UI をインストールして起動](#install)し、目的に合った画面を開きます。

| やりたいこと | 画面 | 解説 |
| --- | --- | --- |
| 今日の優先事項と直近の予定を確認する | **今日（Today）** | [今日の一覧](life-hub.md) |
| レコードを検索・編集し、タスクをカードで整理する | **アイテム（Items）** | [絞り込みと並び替え](#itemsの絞り込みと並び替え)、[タスクのボード表示](#タスクのボード表示) |
| 日時のあるレコードを一覧またはカレンダーで見る | **予定（Agenda）** または **カレンダー（Calendar）** | [Agenda の詳細](#agendaからレコード詳細を開く)、[カレンダーの表示モード](#gui) |
| スマートフォンから記録・在席状況を更新する | `/capture` または `/state` | [クイックキャプチャ](#モバイル向けクイックキャプチャ)、[在席状況](#モバイル-state在席状況) |
| 1 日の計画を立て、過去の活動を振り返る | `/planner` | [Day Planner](#モバイル-day-planner)、[画面構成の共有](#plannerの表示カスタマイズ) |
| デスクの画面に必要な情報をまとめて表示する | `/desk` | [Desk と画面構成の共有](#desk-desk) |
| 共用ディスプレイに常時表示する | **Display** または **Kiosk** | [常時表示モード](#display-mode) |

外部連携・サーバー運用には [REST API](#rest-api)、[MCP サーバー](#mcp-server)、
[Web 通信のセキュリティ](web-transport-security.md)、
[本番環境の導入手順（英語）](../deployment/ubuntu-server.md)を参照してください。

Web interface は任意機能です。FastAPI と uvicorn を使いますが、core parser と
CLI は外部依存なしのままです。

## 実環境テスト時のバージョン確認

WebUI右上の **?（ヘルプ）** を開き、先頭の **実行環境情報** で `lifetxt version` と `Git commit` を確認できます。**実行環境情報をコピー** を押すと、試験報告へ貼り付ける2項目が取得できます。HTTPなどでクリップボードAPIが利用できない場合は、コピーできるテキストがダイアログに表示されます。

Git SHAは**サーバー起動時に読み込むlifetxtパッケージのソースcheckoutのHEAD**です。Git checkoutがないパッケージ導入などでは `—`（取得不可）になります。値は起動時のスナップショットなので、コードを更新した場合はサービスを再起動してから確認してください。未コミット変更や実行中に入れ替わったファイルまで含めた完全な実行内容の証明ではありません。GitHubの最新mainと自動照合する機能でもありません。

## 変更履歴を読む

レコード詳細で**履歴**を選びます。イベントの見出しと状態の変化を読みやすく表示し、元の状態記号も残します。日時と日付見出しはワークスペースのタイムゾーンに従います。各イベントの**技術情報**を開くと、元の日時・トランザクション・リビジョン・payloadを確認できます。

**全件・過去7日・過去30日**で期間を選択します。**期間を指定**はブラウザの入力ダイアログを使わず、**詳細フィルタ**を開きます。オフセットまたはZ付きISO日時・イベント種別・表示上限を指定して**適用**、条件を戻すときは**解除**を選びます。絞り込み・順序・完全性の判定は従来の履歴APIが行います。

履歴の完全性・警告・表示件数/総件数は常に表示します。**履歴の範囲・診断・技術情報**には、元の制限コード・領域別の完全性・無効イベント・診断情報を保持しています。「確認可能な履歴は一部です」は、過去に変更がなかったことを意味しません。履歴の参照ではレコードを書き換えず、古い応答が別レコードや新しいフィルタ結果を上書きしないようにしています。

## レコードの概要を読む

レコードを開くと、本文と主要なフィールドが先に表示されます。**期限（due）**と**実施予定（do）**は区別されます。タイムゾーン付き日時はワークスペースのタイムゾーンとともに表示します。日時にポインターを置くか、**出典・技術情報**を開くと元の値を確認できます。日付のみ・タイムゾーンなしの値はそのまま表示します。

**その他のフィールド**には任意のメタデータ、**出典・技術情報**にはID・ファイル/行・原文があります。添付参照の有無と作業セッションの状態は常に表示し、必要なときに**添付ファイルを選択**または**作業セッションの操作**を展開します。当該タスクで作業中なら操作欄が自動展開します。各見出しはTabで選び、Enter/Spaceで開閉できます。利用可否・エラー・アップロード結果は閉じても確認できます。

完了・取消済みのレコードでは完了操作を表示せず、読み取り専用では編集できない理由を示します。削除は**その他 → 削除**から実行し、従来の確認が表示されます。既存の書込処理・リビジョン検証・権限は同じです。

## install

配布パッケージから Web UI に必要な依存関係を含めてインストールします。

```sh
python -m pip install "lifetxt[web]"
```

ソースからインストールする場合は、リポジトリのルートで
`python -m pip install ".[web]"` を実行します。

## 起動

既存のファイルをブラウザーで開きます。

```sh
python -m lifetxt web life.txt --host 127.0.0.1 --port 8000
```

最初のファイルを作る場合は、新しいワークスペースで先に
`python -m lifetxt init` を実行します。ブラウザーを自動で開かずに
サーバーだけを起動する場合は `serve` を使います。

```sh
python -m lifetxt serve life.txt --host 127.0.0.1 --port 8000
```

ブラウザで開きます。

```txt
http://127.0.0.1:8000/
```

### モバイル向けクイックキャプチャ

`http://127.0.0.1:8000/capture` のように `/capture` を開くと、記録に必要な
操作だけを表示する画面へ直接移動できます。この URL をブックマークするか、スマート
フォンのホーム画面へ追加してください。Web UI 全体と同じ正規のクイック追加経路と
省略記法（`@project`、`#tag`、`!priority`、`^due`、または完全な life.txt 行）を
使用します。保存に成功すると、送信後に編集していない入力を消去し、入力欄へフォーカスを戻します。
応答待ちに入力した下書きや、保存に失敗したときの入力はそのまま残ります。

Web UI はアプリマニフェストとスマートフォン向けサイズの life.txt アイコンを配信します。
対応するモバイルブラウザで `/capture` を表示し、**ホーム画面に追加**または**インストール**
を選ぶと、ホーム画面のショートカットからクイックキャプチャを直接開けます。対応する
プラットフォームでは単独のアプリ表示になります。

クイックキャプチャはオンライン専用です。オフラインキャッシュや変更キューは追加せず、
Web サーバーの `no-store`、認証、読み取り専用、書き込み先の規則も変更しません。

todo.txt記法で書いたtaskを1件記録する場合は、**todo.txt（Preview必須）**を選びます。
既定は従来どおりQuickです。サーバー側の共有todo.txt adapterが、title、status、type、
priority、日付、project、context、保持するすべての`key:value` field、警告をPreviewへ
表示します。内容を確認してから**確認して記録**を選んでください。プレビューの取得中や表示後に
入力内容や形式を変えた場合は、再度プレビューしてください。workspaceの変更でも再Previewが必要です。
不正・複数行入力、古いrevision、
他のworkspace参照元の変更、認可／CSRF拒否、読み取り専用workspaceでは書き込みません。
複数taskには明示的なfile変換／import経路を使用してください。

自動モバイル検証では、headless Chrome 上で 320、360、390、430 CSS px の縦画面と、
横向きの低い画面、ソフトウェアキーボード表示を想定した低い viewport を確認します。
横 overflow、タッチ対象サイズ、初回・再送後の focus、キーボード送信、todo.txtの
Preview／確認、成功・失敗表示、重複送信抑止、英語・日本語表示が対象です。これはブラウザ
エミュレーションであり、実機
検証ではありません。iOS Safari / Android のブラウザUI、safe area、ソフトウェア
キーボードによるリサイズ、ホーム画面アイコンの実表示は対象実機で確認すべき残余リスクです。

### モバイル State（在席状況）

`http://127.0.0.1:8000/state` のように `/state` を開くと、自分（`person:self`）の
在席状況を確認・変更できます。現在の状態・活動名・開始時刻・経過時間を大きく表示し、
終了済みレコードは「前の状態」として区別します。未設定と取得失敗も区別します。

対応可能・取り込み中・集中・会議中・離席中・オフラインはタップですぐ保存します。
**その他の状態**から移動中・作業中・睡眠中・**カスタム…**を選べます。
**活動名・メモを添える**で任意のタイトル／メモを入力できます。
同じ状態の再指定では開始時刻・タイトル・メモを維持します。同じ状態で内容を変えるには
**同じ状態でも再開始する**を選んで新しい区間を記録してください。
**現在の状態を終了**は区間を閉じるだけです。「オフライン」は新しい区間を開始します。
canonical値は翻訳せず、既存の`web.presence.states`色クラス上書きにも従います。

メインWeb UIの **機能一覧 → チームと通知 → State · クイックステータス** からも開けます。
Stateは自分の在席状況を素早く変更する画面です。既存の **ステータス・最新** は各人の
最新／進行中の状態、**チーム・在席** は在席・作業量・メッセージを扱い、役割を維持します。
小さな **Web UI全体を開く** フッターリンクから全体の画面へ戻れます。

ホーム画面から起動するには、対応モバイルブラウザーで `/state` を開き、
**ホーム画面に追加** または **インストール** を選びます（iOSは対応するブラウザーの
共有メニュー等）。専用の `/state.webmanifest` は **State** という名前で `/state` を
起動し、既存のlife.txtアイコンを使います。Capture／Plannerの起動先は変更しません。
利用可否・メニュー名・独立アプリ表示はブラウザー依存で、インストール要求は強制しません。
追加後はオンラインでショートカットを開き、Stateが起動して確認済み状態を再取得できるかを
実機で確かめてください。manifestやアイコンの配信だけでは実機インストールの確認にはなりません。
ページ・manifest・アイコン・APIには既存認証が適用されるため、認証済みプロキシ等が
独立起動時にも機能する必要があります。ショートカットはBearer認証情報を引き継ぐ保証や
認証回避の仕組みではありません。

日本語／英語（`?lang=ja`または言語選択）と自動／ライト／ダークに対応します。
既存のWeb認証接続、読み取り専用／書き込み先設定、Status APIを使用し、認証入力画面は
追加しません。Bearer保護された環境では、`/planner`と同じ認証済みブラウザー／プロキシ
接続を通して開いてください。

オンライン専用で、書き込みキューや自動再試行はありません。端末の通信断と在席状態の
「オフライン」は別です。表示したスナップショットの`If-Match`を送信し、入力中の詳細は
バックグラウンド取得後も編集開始時のrevisionを保ちます。競合・結果未確定時は
**再読込**で最新状態を明示的に確認してください。入力は保持するので、確認後に必要な
場合だけ再送できます。保存成功後の再取得を確認してから表示を更新し、保存応答後の
再取得失敗は区別して、**再読込**が成功するまで次の書き込みを止めます。
再接続・タブ復帰・1分ごとの自動取得では表示を更新しても、この書き込み停止は解除しません。
手動の再読込が失敗した場合も停止と入力を保ち、手動の再読込が成功した後にだけ
明示的に再送できます。

表示中は1分ごと・タブ復帰時に再取得します。経過時間にはworkspaceの時計・タイムゾーンを
使用し、不正な日時や夏時間切替で曖昧なnaive日時は推測せず「取得できません」と表示します。
Chromium利用時は`tests.test_web_state_ui`でviewport・キーボード・AXを検証できます。
実機Safari／Android、実際のsafe area・ソフトウェアキーボードのリサイズ、スクリーン
リーダーでの受入は実機確認事項です。Chromium自動検査ではsafe-area相当の余白、
詳細入力・Endへのスクロール到達、ネイティブのタブ順／フォーカス、全体画面への復帰、
戻る／再読込、障害時入力保持を確認します。VoiceOver／TalkBack、実際のiOS safe-areaや
ホーム画面インストールを保証するものではありません。Service Worker・オフラインキャッシュ・
書き込みキューは追加しません。

### モバイル Day Planner

ヘッダーの **トップへ** を押すと、Planner と同じ表示言語で Web UI のトップが開きます。

別画面のDay Plannerは `/planner` で開きます。既定は日表示で、共有の予定、タスク、
習慣、メモ、選択日のJournalを表示します。**週**に切り替えると、月曜から日曜までの
予定、リマインダー、期限、日付付きタスクを一覧できます。前後の移動幅は表示モードに応じて
1日または1週間です。週表示で日付を選ぶと、その日のDay表示に移動します。
`?date=YYYY-MM-DD` で選択日を保持し、`?view=week` で週表示を開きます。
`?view=month`では月曜始まりの月間カレンダーを開きます。月表示は共有Agendaへ1回のrange
requestを行い、item title一覧ではなく件数に基づくboundedな密度を示します。完全な週に必要な
前後月の日付も選択でき、選ぶと詳細を扱うDay表示へ移ります。`?lang=ja` は日本語表示です。
週／月表示は読み取り専用で、Day表示では既存のCapture・item APIで
記録します。作成したデータは通常の `life.txt` レコードとしてWeb UIとCLIから参照できます。
Planner専用のホーム画面manifestを使い、`/capture` の起動先は維持します。どちらもオンライン専用です。

今日の日表示の**時間帯別レビュー**を展開し、朝・昼・夕・夜から任意に選ぶと
振り返りの質問が切り替わります。完了実績は選択日全体・選択中のスコープの記録で、
時間帯別に推測したものではありません。不完全・取得不可も明示します。
現在のタスク候補から重要なものを最大3件選択し、既存のタスク詳細や
**今日のおすすめ / Daily Flow**へ進めます。選択は記録や提案を自動変更せず、
日表示の再読み込みで解除されます。読み取り専用でも利用でき、
カスタマイズでreviewを非表示にするとこのパネルも非表示になります。
今日の自動強調表示とは独立しています。

複数ファイルを同時に読めます。作成、更新、削除は既定では最初のファイルに対して
行います。変更先を明示したい場合は `--write-file` を使います。
path には `projects/**/*.life.txt` のような glob も指定できます。ディレクトリを指定した場合は、
life.txt 風の `.txt` ファイルを読み込みます。

```sh
python -m lifetxt serve life.txt .generated/google_calendar.life.txt --write-file life.txt
python -m lifetxt serve "projects/**/*.life.txt" --write-file life.txt
python -m lifetxt serve "projects/**/*.life.txt" --write-file life.txt --read-only
```

公開用 dashboard や常時表示 display など、閲覧と行 validation は許可しつつ
source file を変更させたくない場合は `--read-only` を使います。

### 習慣のきっかけと最小版

life.txt の習慣（`H`）を編集し、任意の詳細キー `habit_cue:` と
`habit_minimum:` の一方または両方を追加します。

```text
[ ] H "英語を5分" on:2026-12-14 repeat:weekdays habit_cue:"朝食の後" habit_minimum:"単語を1つだけ"
```

保存後に `/planner` の日表示を開くと、「習慣」カードに設定した内容が
表示されます。今日の編集可能なカードで最小版を設定している場合は、
「最小版を記録」を選べます。通常の実施は「完了を記録」を選びます。
どちらも `done:` に日付を保存し、最小版の場合は `habit_minimum_done:` にも
同じ日付を保存します。その日の日表示では「最小版を記録済み」と表示されます。
検証時にカスタムキーの警告（W106）が出ることがあります。値は保持されます。

### 習慣の休みを記録する

Day Plannerの今日の日表示で、編集可能な習慣カードの「今日は休む」を選びます。
その日のカードに「休みを記録済み」と表示され、後から日付を開き直しても確認できます。
当日中は「休みを取り消す」で実施を記録できる状態に戻せます。
休みの日付は `habit_rest:` に保存され、`done:` やStatsの実施日数には加わりません。

### 習慣を再開して週を振り返る

今日が予定日で、過去35日以内の直近の予定日に記録がなければ、習慣カードに再開の
案内が表示されます。最小版を登録している場合は、そこからの再開を案内します。
予定日を判定するには、繰り返しルールと `on:` などの基準日を設定します。

Plannerの日表示で **習慣の週次レビュー** を開くと、選択日を含む月曜から日曜までの
予定日数と、通常版・最小版・休み・未記録・記録待ちを確認できます。同じ日の
各習慣には月曜から日曜までの日別表示があり、通常版・最小版・休み・未記録・記録待ち・予定なしを確認できます。
複数回は1日と数え、選択した週に現在の繰り返し設定を適用します。調整したい
習慣は **詳細** を選び、既存の編集画面で変更できます。

### 今日の重点タスク

`/planner` の今日の日表示で、タスク欄の **今日の重点タスク** から実行可能な
タスクを最大3件追加できます。解除は各行の **解除** を選びます。完了や詳細は
既存の操作を使います。選択はブラウザ内で日付と表示スコープごとに保存され、
life.txt は変更しません。完了・削除・ブロックされたタスクは再表示時に除外されます。
IDのないタスクは選択できません。保存領域またはワークスペース識別情報が利用できない
場合、選択はページを開いている間だけ保持されます。

### Plannerの更新リビジョン

PlannerのQuick Capture、Note・Journalの作成／編集、タスク完了、習慣の記録は、
Webの正規リビジョンを `If-Match` ヘッダーで送信します。`ETag` /
`X-Lifetxt-Revision` から取得し、必要なら `/api/revision` で発見して、成功した応答の
リビジョンを保持します。`observe` / `required` のどちらでも互換フォールバックを
使わずに更新できます。この修正を使うための設定変更は不要です。

編集は対象レコードを読み取った時点、Quick Captureはフォームを開いた時点の
リビジョンを使います。バックグラウンドの読み取りで、編集中の更新前提条件を
差し替えることはありません。競合時は自動再送せず、フォームと入力を保持します。
入力を控えてから日表示を再読み込みし、最新の内容を確認してやり直してください。
タスク・習慣のエラーはPlannerのフィードバック欄に表示します。リビジョンを取得
できない場合は、前提条件なしで送信しません。CaptureのJSONにある
`expected_source_revision` はクライアント互換用として維持しますが、更新の前提条件は
汎用の `If-Match` ヘッダーであり、JSONフィールドで代用することはできません。

#1162の修正をデプロイした後、各操作で `/api/revision-metrics` の
`legacy_fallback_total` が増えないことを確認してください。失敗した観測証跡を保存し、
承認済みのリセット後に #290 の14日間連続ゼロ観測を再開します。マージやローカル
テストだけで #289/#290 が完了したり、本番を `required` に切り替えられるわけでは
ありません（#291）。

## MCP Server

MCP-compatible AI client から使う場合は、外部依存なしの stdio MCP server を起動できます。

```sh
python -m lifetxt mcp life.txt
python -m lifetxt mcp life.txt .generated/google_calendar.life.txt --write-file life.txt
python -m lifetxt serve life.txt --mcp
```

MCP tool は `list_items`、`get_item`、`create_item`、`update_item`、
`mark_done`、`delete_item`、`get_agenda`、`get_graph`、`get_blockers`、
`list_links`、`list_status`、`list_notifications`、type `M` message 操作を提供します。
読み込んだ source file は `lifetxt://source/N` resource としても参照できます。
複数 file を読み込む場合、read tool は全 file を走査し、write tool は `--write-file` のみを変更します。
`--read-only` を付けると write tool は無効になります。

## Todayで残りのレコードを表示する

Todayのレコード一覧が8件を超える場合は、**残りのレコードを表示** を選ぶと、
同じ一覧の9件目以降を元の順序で展開します。もう一度選ぶと閉じます。
各一覧は独立して開閉でき、再読み込みすると閉状態に戻ります。
取得済みの同じ一覧を表示するため、絞り込み条件や対象は変わりません。
Status・Projects・承認待ちリクエストの専用表示は今回の対象外です。

## Agendaからレコード詳細を開く

Agendaのリンクになっているタイトルを選ぶと、元レコードの詳細が開きます。
反復予定も同じ元レコードへ移動します。元レコードのIDがないタイトルは通常の文字表示です。
Tab・Enterで操作でき、新しいタブでも開けます。リンクにはAgendaの期間・絞り込み条件が
保持されます。詳細画面では既存のレコード権限が適用されます。

DashboardのToday agendaカードでも同じタイトルリンクを利用できます。
リンクを選ぶか、TabでフォーカスしてEnterを押すと、Dashboardから離れずに元レコードの詳細が開きます。
新しいタブで開く場合は現在のURLの条件を保持します。IDがない予定は通常の文字表示です。

Dashboardの「Needs attention」のタイトルは詳細を開くボタンです。
クリック、またはTabで選んでEnter・Spaceで操作できます。ID付きはIDで最新の詳細を取得し、
IDなしは取得済みの行（出典・読み取り専用情報を含む）を表示するため、行番号だけで別ファイルを検索しません。
ただし、IDなしの共有URLは既存の行番号による代替指定のままで、出典ファイルまでは識別できません。

DashboardのNeeds attentionでは設定件数を最初に表示します。「残りのレコードを表示」を選ぶか、見出しでEnter・Spaceを押すと、取得済みの同じ一覧の残りを開閉できます。再読み込み時は閉じます。

DashboardのToday agendaでも「残りのレコードを表示」で同じカード内に続きを開閉できます。予定の期間・順序は変わらず、展開したタイトルも同じ元レコード詳細リンクを利用できます。再読み込み時は閉じます。

## Itemsの絞り込みと並び替え

画面幅が680 CSS pxを超える場合、Itemsに種類・Sort・Order・Group・Limit・
Saved view・Area・Exportが直接表示されます。680 CSS px以下では
**Filters（絞り込み）** を開いて操作してください。EnterまたはSpaceでも開閉できます。
スマホ幅で閉じた後に画面を広げても、操作欄が再表示されます。
画面幅を変えても、選択した絞り込み・並び替え条件は保持されます。

**すべての種類** を開くと、表示したい種類に複数チェックを入れられます。
チェックしたいずれかの種類に該当するアイテムが表示されます。選択を解除するには、
選択欄の **すべての種類** を押してください。life.txt のエクスポートにも同じ絞り込みが適用されます。

### タスクのボード表示

アイテムの見出し横にある **カンバン** を選択します。現在の検索・絞り込み結果から
タスク（`T`）を取り出し、並び順を保って未着手・進行中・完了の列に表示します。
延期や中止などのタスクは **その他の状態** から開けます。

- スマホなど幅の狭い画面では、ボード上部の状態ボタンから目的の列へ移動できます。
- PC ではカードを列へドラッグします。スマホやキーボードではカードの **移動先…** で列を選び、**移動** を押します。
- カードのタイトルを開くと、既存の詳細画面から期限やタイトルを編集できます。
- 未着手・進行中列の **＋ タスクを追加** を押して、選んだ状態でタスクを作成します。

移動は状態変更として保存され、一覧にも反映されます。現在の絞り込みに合わなくなった
カードはボードから消えます。読み取り専用のカードは閲覧できます。
ページを再読み込みしたり URL を開き直したりすると、ボード表示が復元されます。
ブラウザーの戻る・進むでも表示形式を復元でき、**一覧** を選ぶと URL からボード設定が外れます。


## Itemsからlife.txtを出力／複数レコードを一括追加

1. Web UIの **Items** タブを開き、検索・状態・種類などで絞り込みます。
2. Items見出しの右側にある **⇩ life.txt (.txt)** を押します。従来の **Filters → Export… → life.txt (.txt)** からも出力できます。
3. ブラウザが条件に一致するネイティブFormat 1.0のUTF-8 `.txt` ファイルをダウンロードします。表示件数用の `Limit` は無視します。出力前に現在のフィルタと送信先を確認してください。Saved Viewを選択中はそのView定義（固有のlimitを含む）、Areaを選択中はそのAreaのopen itemだけが対象です。
4. **複数レコード / Bulk input** を選び、ネイティブのlife.txtを複数レコード貼り付けます（例: `[ ] T "資料を確認する" do:2026-10-12` の次行に `[ ] T "報告書を提出する" due:2026-10-15`）。
5. **Preview** で既存workspace＋提案batchの診断を確認します。各レコードの全文・detailsと入力原文を展開して照合できます。エラー時も原文は残ります。**入力内容を変更したら必ず再Preview**してください。構文が通ってもAI生成文が元の意図に合うかはユーザーが確認します。
6. 書き込み可能な場合にだけ **すべて追加 / Add all** が有効になります。確認ダイアログを承認すると、既存の `POST /api/items/batch` で全件を一度に追加します（最大500レコード／512 KiB）。失敗・競合時は入力を保持し、自動再送しません。通信失敗で保存結果が不明なときは、Itemsや実ファイルを確認してからやり直してください。

Batch の検証では、Web の読み取りワークスペース全体にある設定済み ID と、送信した各レコードの全 ID 値を比較します。`ids.key` / `api.id_key` によるカスタムキーにも対応し、衝突時は `DUPLICATE_ID` を返して書き込み可能ファイルを変更しません。Add allはcontextを含むPreview以降に検出した変更も拒否し、再Previewを求めます。最終CASの対象は保存先1ファイルで、最終snapshot後に別の参照元が変わる余地があります。

既存parseとbatchは、現在の対応バージョンより新しい入力 `#! format_version:` 宣言を
`UNSUPPORTED_FORMAT` として拒否します。ワークスペースを含むPreviewでは、
未対応宣言のある既存参照元をworkspace errorとして表示し、追加を止めます。
Native batchは、書込先の未対応宣言を既存契約の `UNSUPPORTED_FORMAT_VERSION` で拒否し、
宣言を削除・黙って変換しません。

この画面は**新しいレコードの追加**に対応します。既存レコードの一括置換やAIとの自動同期には対応しません。外部生成AIにエクスポート内容を貼る場合は、機密情報が含まれないことを確認してください。

外部AIへ渡す前の全文選別、未共有参照先・日時の補足、新規提案の確認、Chromeでの
同名保存先への上書き失敗の対処は[手動共有ガイド](./ai-integration.md#外部aiへ手動共有する手順)
を参照してください。Previewのwarning 0は、設定外の参照元、保存時までworkspaceが不変であること、意味の一致の保証ではありません。

### 選択したレコードをQRで共有する

Itemsの **リスト** で共有する保存済みレコードにチェックを入れ、**QRで共有** を押します。
本文を確認して **QRを表示** を押すと、その場で読み取ったりPNG画像として保存したりできます。
QR一枚の上限はUTF-8で600バイトです。上限を超えたときは、同じ画面から
**選択したレコードを.txtで保存** できます。インデントで親を示すレコードは
親参照を明示して出力するため、元の並び順から切り離して取り込めます。

受け取り側では **複数レコード入力** を開き、**カメラでQRを読む** または
**QR画像を読み込む** を選びます。カメラにはブラウザの許可とHTTPSやlocalhostなどの
安全な接続環境が必要です。LAN内のアドレスへHTTPで接続している場合は、
20 MB以下のPNG・JPEG・WebP画像を使えます。ブラウザが画像を読み取り、
復元したテキストを現在のlifetxtサーバーへプレビュー用に送ります。
レコードと診断を確認し、保存する場合だけ **すべて追加** を承認してください。
既存のIDとの衝突は追加を止め、取り込み先に存在しない参照先は診断に表示されます。

QR画像を入手した人はレコードの本文を復元できます。共有前に、含まれるレコードと詳細を確認してください。

### ワークスペースを含むPreview API

`POST /api/items/preview` は `{"text":"[ ] T New id:new ref:existing\n"}` を受け取ります。
#1187のbounded snapshotから既存workspaceと提案batchを共有Coreで照合します。
既存参照とbatch内の先行参照を解決し、W215（未解決）、W227（依存循環）、
W218（曖昧な参照）、W203（日時）、W106（custom key）はwarningのまま表示します。
全ID値の衝突は `core_code: W213` を持つ `DUPLICATE_ID` errorとして追加を止めます。
既存workspaceのerrorも区別して表示し、追加を止めます。warningだけなら追加できます。

Itemsの **複数レコード / Bulk input → Preview** で、各レコードを展開して本文・日時・
参照を含む全detailsを確認し、**入力原文** と照合してください。**診断** に全診断と
batch／番号付きworkspace参照元・行を表示し、**検証範囲** に参照元数と省略件数を表示します。
編集後は再度Previewが必要です。入力を編集した場合や古い応答が遅れて届いた場合、
古いレビューでは追加できません。意味はあなたが確認してください。

応答は `ok`、`item_count`、全提案 `items`、全 `diagnostics`
（severity/code/category/line/source、`scope: batch|workspace`）、`context_token`、
`input_digest`、`source_revision`、`read_only`、`review_scope` です。
参照元は設定順の `workspace:N` または `batch` で、privateな参照元パスと既存レコード本文は返しません。
`review_scope.record_count` は既存＋提案、`workspace_record_count`／`batch_record_count` は各件数、
`workspace_records_returned` はfalseです。`omitted_records` は省略した**提案**レコード数、
`omitted_diagnostics` は省略診断数で、いずれも0です。

`input_digest` は改行を正規化しない入力UTF-8文字列そのもののSHA-256です。
`context_token` は `batch-preview-v1:` ＋ ASCIIの
`context fingerprint + ":" + input_digest` のSHA-256です。
変更検出のidentityであり、保存の認可tokenではありません。
読み取り専用でもレビューできますが、追加はできません。
既存の `POST /api/items/parse` は入力文字列のみの解析を維持し、
`POST /api/items/batch` はtoken未指定の既存clientの契約を維持します。

上限は提案500論理レコード／入力UTF-8 512 KiBです。
不正なフィールドは400（JSON不正・本文欠落はframeworkの422の場合あり）、
容量超過は413、未対応Format宣言／件数超過は422です。
参照元の読取不能・必要ファイル欠落・不安定なsnapshot等は503 `CONTEXT_UNAVAILABLE` と
安全なreasonを返し、tokenを返しません。

名前付きWorkspaceで `serve` の位置引数にパスを指定しない場合は、従来どおり
解決された全入力を使用します。既定で表示する参照元だけを配信する場合は、
その全ファイルを位置引数に指定してください。たとえば、既定表示の参照元が
2つあり、archive に `default_visible: false` を指定した場合は次のように起動します。

```sh
lifetxt --config /data/.lifetxt.json --workspace personal serve \
  /data/life.txt /data/.generated/google_calendar.life.txt \
  --write-file /data/life.txt
```

Native一括入力とQuick Capture／Deskのtodo.txtプレビューは、Webが実際に読み込む
ファイルを検査します。起動時に除外したarchiveのレコードはIDや参照の検査対象からも
外れます。書込先は実効読込ファイルに含め、選択中のWorkspaceで書込可能として
宣言してください。generated／archiveは書込先に指定できません。

名前付きWorkspaceと旧形式 `paths` のglob／ディレクトリは、スナップショット取得の
たびに再解決します。参照元は順序を問わず集合で比較します。glob／ディレクトリに
一致するファイルが増減した場合は、Webの読込対象から除外した参照元でも再起動が必要です。
固定パスで `required: true` を指定していない参照元は、ファイルがなくても読込一覧に残ります。
作成・削除でトークンが変わるため、保存前に再プレビューしてください。
名前付きWorkspaceを使わない固定パス指定は、従来どおり `fixed_paths` です。

`source_membership_changed` または `manifest_unavailable` が返った場合は、
`lifetxt --config /data/.lifetxt.json workspace validate --all` で設定を確認してください。
起動引数が選択中のWorkspaceの全入力または既定表示の全入力と一致することと、
書込先が適切であることを確認し、サーバーを再起動して再プレビューしてください。

外部での設定ファイル編集は再読み込み／再起動が必要で、tokenは実効runtime configを含みます。
snapshotは回数制限付きの再読取で、workspace全体のlockではありません。

### contextを再検証する保存API

`POST /api/items/batch` に `context_token` を指定すると保存直前にworkspaceを再検証します。

```json
{"text":"[ ] T New id:new ref:existing\n","context_token":"batch-preview-v1:<小文字hex64桁>","expected_source_revision":"<Previewのsource_revision>"}
```

`If-Match` も同じPreviewのrevisionを指定します。サーバーはworkspaceを再取得し、
共通Coreで既存＋提案を再検証します。新しいhealthのrevisionで古いtokenを有効にはできません。
入力／contextの変化や取得不能は409 `CONTEXT_CHANGED`、`saved: 0`、
`repreview_required: true` と安全な `reason` を返します。hash不一致は
`context_or_input_changed`、取得不能は `source_unavailable`／`snapshot_unstable`／
`source_membership_changed` 等です。stateless tokenから変更した参照元を特定できません。
参照元を修正して再Previewしてください。起動時に展開したglob等の構成変化は
サーバーの再読み込み／再起動が必要です。エラーにtoken・privateパス・既存本文を返しません。

不正なtoken（明示nullを含む）は400 `CONTEXT_TOKEN_INVALID`、本文のrevision欠落は
428 `REVISION_REQUIRED`。入力上限／未対応Formatは413／422を維持します。
token照合後、変更のないcontextで検証エラーがある場合は422 `VALIDATION_ERROR`／
`DUPLICATE_ID`、`saved: 0`。警告は警告のままです。endpoint内ではcontext不一致を
重複IDより優先します。既存の認証・時計・If-Match middlewareは先に判定され、
古いIf-Matchや書込直前の保存先競合は409 `CONFLICT`、読み取り専用は403です。
token未指定の既存clientはrevisionのみの従来契約を維持します。

保証は保存先1ファイルのCASです。**最終snapshot後から書込までに他の参照元が変わる
余地があり、遅れて重複IDが追加される場合もあります**。workspace全体の直列化・原子性は
保証しません。外部の設定編集は再起動が必要です。tokenは変更検出用で、認可や人間が
レビューした証拠ではありません。意図や未設定の参照元はあなたが確認してください。

### Bulk inputの競合回復

1. **Bulk input**に貼り付けて**Preview**を実行し、入力原文・各レコード・診断を展開して確認します。
   警告だけなら追加できます。読み取り専用はPreviewのみです。入力だけのparseでは追加できません。
2. 意味を確認して**すべて追加 / Add all**を選びます。UIはそのPreviewの入力原文・token・revisionを
   本文とIf-Matchに指定し、healthの再取得でレビュー済みrevisionを置き換えません。
3. context変更／保存先CASの409では保存せず、入力を残してAdd allを無効にします。
   表示に従い、読取不能な参照元の確認、他の編集の完了待ち、構成変更後のサーバー再起動を行ってください。
   あなたが再度Previewを選び、更新された結果をレビューしてから追加します。
4. 重複IDの422はIDの修正、それ以外の検証422は入力の修正を案内します。
   読み取り専用403、容量413、レビュー／revision欠落も区別します。
   通信結果不明の場合は**ItemsとID**を確認してから再Preview・再試行してください。自動再送はありません。

入力編集、modalの開き直し、Preview／保存失敗、古い遅延応答でレビューのbindingを無効にします。
入力欄へfocusし、各details／summaryをキーボードで展開できます。全レコード・診断を確認でき、
live regionで状態を通知し、保存中以外はEscapeで閉じられます。
保存成功後のItems更新だけが失敗した場合は、レコードが保存済みであることを案内します。
複数参照元全体の原子性や意味の正しさを保証するものではありません。

## REST API

| Method | Path | 目的 |
|---|---|---|
| `GET` | `/api/health` | 読み込み path と書き込み先を表示 |
| `GET` | `/api/config` | Web UI が使う公開 runtime config を表示 |
| `GET` | `/api/items` | item 一覧。filter 指定可能 |
| `GET` | `/api/personal-context` | `person:self` の共有resolverによるcurrent-only Personal Context capsuleを最大100件のbounded pageで返す。`include_stale=true` を明示するとstale recordだけを追加し、`offset` で後続ページを取得できる。responseには共有health由来の`current`/`stale`件数、`total_count`、`has_more`を含む |
| `POST` | `/api/personal-context/{id}/reconfirm` | staleかつwritableなPersonal Context recordを明示的に再確認する。pageの`source_revision`を要求し、exact-IDのCAS経路で`updated:`だけを更新する。並行変更時は`409`で安全側に失敗する |
| `POST` | `/api/personal-context/preview` | 最大25件のbootstrap factを検証し、ID付与・書き込みなしで通常Note recordの正確な形をpreview |
| `POST` | `/api/items/parse` | raw life.txt 行または body block を解析し、書き込まずに parsed item を返す |
| `POST` | `/api/items/preview` | 既存workspace＋提案batchのCoreレビュー。全提案・全診断と入力原文に結び付くcontext tokenを返す |
| `POST` | `/api/items/batch` | bounded な複数 native record を全件検証し、source revision の CAS 付きで原子的に追記する。部分保存は行わない |
| `GET` | `/api/items/export` | Items の実効フィルタ結果を表示用 `limit` 無視で UTF-8 native life.txt として出力 |


| `POST` | `/api/items/raw` | 検証済み raw life.txt 行を書き込み先ファイルへ追記 |
| `GET` | `/api/items/{id}` | 正規の exact-ID 取得 (#837)。数字のみの path segment は下位互換のため 1-based line number として扱われ（旧 `GET /api/items/{line_no}` と同じ）、それ以外（および一致する行が無い数字 ID）は `GET /api/items/id/{id}` と同じ検索で正規 `id:` として解決する。未知の ID は `404` |
| `GET` | `/api/items/id/{id}` | exact `id:` で item を取得 |
| `PUT` | `/api/items/id/{id}` | writable file 内の exact `id:` 一致 item を更新 |
| `DELETE` | `/api/items/id/{id}` | writable file 内の exact `id:` 一致 item を削除 |
| `GET` | `/api/links` | `parent:` / `ref:` / `depends_on:` / `blocks:` / `related:` / `duplicate_of:` / `replaced_by:` / `follows:` / `realizes:` の ID link を表示 |
| `GET` | `/api/graph` | Graph UI 用の `nodes` / `edges` を返す。参照先が見つからない node は `missing: true`。任意の `relations`（comma 区切りの relation key）は `/api/links?relation=` と同じ方法で edge を絞り込む。`root` 指定時は任意の `include_temporal=true` で root の `same_day`/`before`/`after` temporal neighbor（境界付き）を追加 edge として重ねられる（`temporal_window`、既定 7 日）。この場合すべての edge に `kind`（`structural` または `temporal`）が付与される -- `include_temporal` を指定しなければ応答は変わらない。 |
| `GET` | `/api/temporal-thread/{id}` | read-only lifecycle consistency warning を含む共通の bounded `temporal-thread-v1` を返す。任意の `depth`、`nodes`、`window`、`limit`、`stale_after` は CLI/MCP と同じ境界。item drawer に lifecycle group と warning count を表示する。 |
| `GET` | `/api/native-timeline/{id}` | 共通の bounded `temporal-timeline-v1` を返す（#761/#762）。`lifetxt.native_timeline.native_timeline` にそのまま委譲し、Web 固有の temporal logic は持たない。任意の `since`、`until`、`event`、`limit` query parameter は CLI/MCP と同じ契約。未知の `id` は 404、invalid な filter/bound は 422 を返す。item drawer はこの結果を視覚的にグループ化した Native Timeline Explorer として表示する（event、bounds、invalid event 数、limitations、diagnostics）。詳細は下記「Native Timeline Explorer」（#769）を参照。 |
| `GET` | `/api/blockers` | `?id=ID` の推移的 blocker chain を返す(level 1..N、`depth` で深さ制限、既定 5) |
| `GET` | `/api/messages` | type `M` message item を一覧表示。message filter 指定可能 |
| `GET` | `/api/messages/id/{id}` | exact `id:` で Message を取得 |
| `PUT` | `/api/messages/id/{id}` | writable file 内の exact `id:` 一致 Message を更新 |
| `DELETE` | `/api/messages/id/{id}` | writable file 内の exact `id:` 一致 Message を削除 |
| `POST` | `/api/messages/id/{id}/ack` | writable file 内の Message に `ack:` を設定 |
| `POST` | `/api/messages/id/{id}/snooze` | writable file 内の Message に `snooze_until:` を設定 |
| `GET` | `/api/messages/thread/{id}` | `id:` または `parent:` が一致する Message thread を取得 |
| `POST` | `/api/messages/id/{id}/reply` | `parent:{id}` を持つ返信 Message を作成 |
| `POST` | `/api/messages` | message-oriented payload から type `M` item を追記 |
| `POST` | `/api/items` | 書き込み先ファイルに item を追記 |
| `PUT` | `/api/items/{line}` | 書き込み先ファイルの指定行 item を置換 |
| `DELETE` | `/api/items/{line}` | 書き込み先ファイルの指定行 item を削除 |
| `GET` | `/api/agenda` | 日時範囲に関連する agenda record を表示 |
| `GET` | `/api/command-center` | canonical な Daily Command Center。任意の `date=YYYY-MM-DD` で基準日を指定可能。省略時は従来どおりworkspaceの今日 |
| `GET` | `/api/saved-views` | 設定済みの saved view(`saved_views` config)を一覧表示 |
| `GET` | `/api/saved-views/{name}` | 1 つの saved view を実行。`GET /api/items` と同じ `count`/`items`/`query_diagnostics` 形式 |
| `GET` | `/api/areas` | `area:` によるグループを task 進捗と共に一覧表示 |
| `GET` | `/api/areas/{name}` | 1 つの area の project と open item |
| `GET` | `/api/review` | 日付範囲の review report(完了 task、habit 達成率、journal、mood 推移、elapsed 集計) |
| `GET` | `/api/commands` | TUI と共有する slash command の catalog |
| `GET` | `/api/timer` | 実行中の timer |
| `POST` | `/api/timer` | timer 操作。body: `{"action": "start", "id": "t1"}`、`stop`、`cancel` |
| `GET` | `/api/status` | 最新 status / presence record を表示 |
| `POST` | `/api/status` | 直前の open な status を閉じて presence を記録。body: `{"state": "busy"}`、`{"end": true}`、同じ状態を繰り返す場合は `"force": true` |
| `POST` | `/api/items/capture` | Quick入力：省略記法または完全なlife.txt 1行 |
| `POST` | `/api/quick/resolve` | 共通Quick入力を非書込preview |
| `POST` | `/api/shorthand/parse` | 書き込まずに省略記法の展開を確認 |
| `GET` | `/api/notifications` | Message 通知候補を表示 |
| `GET` | `/api/chart/tasks` | task chart data |
| `GET` | `/api/chart/habits` | habit chart data |
| `GET` | `/api/chart/mood` | journal mood chart data。空 bucket は `null` |
| `GET` | `/api/chart/elapsed` | elapsed time chart data |
| `GET` | `/api/chart/habits-heatmap` | habit heatmap data |

`GET /api/agenda` は CLI `agenda` と同じ record を返します。open item が
open な `depends_on:` または `blocks:` 関係で block されている場合、
record に `blocked: true` と `blocked_by` が含まれます。`?blocked=only` /
`?blocked=hide` で blocked record のみ表示 / 非表示にできます。request 時に展開された
repeat record には、可能な場合 `generated: true`、`source_id`、
`occurrence_start`、`occurrence_end`、`occurrence_index`、`repeat_rule` が
含まれます。API は生成された occurrence を source file へ書き戻しません。

`GET /api/command-center` は `lifetxt.command_center.command_center()` が
構築するのと同じ object をそのまま返します。CLI `today` や MCP
`get_command_center` と同じ aggregation で、`next_actions`(`next` や TUI
`/next` と同じ shared actionable-item definition)と、pending/deferred な
Unified Inbox proposal の bounded な `inbox` summary を含みます。
`?horizon=N`(日数、default 3)、`?person=NAME`(未読 message を scope)、
`?mode=today|morning|evening`(presentation のみの metadata。bucket は常に
すべて計算されます)、`?saved_view=NAME`/`?area=NAME`（personalization
scope。`lifetxt.command_center.scoped_items()` に委譲しており、`lifetxt today
--saved-view`/`--area` や MCP `get_command_center` の `saved_view`/`area`
引数と同じ scope です。不明な名前や両方の同時指定は 400）を受け付けます。
bucket の完全な一覧は [life-hub.md](life-hub.md) を参照してください。

`GET /api/saved-views` と `GET /api/saved-views/{name}` は、CLI の
`view list`/`view run` と同じ named query である `lifetxt.saved_views` に
完全に委譲します -- query grammar を route 側で重複実装しません。
`GET /api/areas` と `GET /api/areas/{name}` は `lifetxt.areas` に委譲し、
item と project を `area:` detail でグループ化します。存在しない saved
view や area 名は engine 自身の error message を伴う 404 になり、不正な
saved query は 400 になります。Items view の filter bar には **Saved
view** と **Area** の select が追加されており、選択すると表示中の行が
その view/area の item に置き換わります。TUI の `/saved` と `/area`
command と同じ挙動です。

item payload 例:

```json
{
  "status": "[ ]",
  "type": "T",
  "title": "Write Report",
  "details": {
    "due": ["2026-06-12"],
    "project": ["university"]
  }
}
```

item response には、Markdown を含みやすい field 用に sanitized HTML を入れた
`markdown` object が含まれます。

```json
{
  "title": "Research **day**",
  "details": {"body": ["**Done**"]},
  "markdown": {
    "title": "Research <strong>day</strong>",
    "details": {
      "body": ["<p><strong>Done</strong></p>"]
    }
  }
}
```

raw の `title` と `details` は変更されません。`markdown` HTML は safe life.txt
Markdown subset から生成され、raw HTML は escape されます。

例:

```sh
curl "http://127.0.0.1:8000/api/items?kind=T&open_only=true"
curl -X POST "http://127.0.0.1:8000/api/items/parse" \
  -H "Content-Type: application/json" \
  -d '{"line":"[N] J \"Research day\" on:2026-06-23\n| Wrote notes"}'
curl "http://127.0.0.1:8000/api/graph?root=task_001&depth=2"
curl "http://127.0.0.1:8000/api/graph?relations=depends_on,blocks"
curl "http://127.0.0.1:8000/api/graph?root=task_001&include_temporal=true"
curl "http://127.0.0.1:8000/api/messages/thread/msg_001"
curl "http://127.0.0.1:8000/api/agenda?around=now&window=1d"
curl "http://127.0.0.1:8000/api/status?active=true"
curl -X POST http://127.0.0.1:8000/api/status \
  -H "Content-Type: application/json" -d '{"state": "busy"}'
curl -X POST http://127.0.0.1:8000/api/items/capture \
  -H "Content-Type: application/json" -d '{"text": "Buy milk @home ^tomorrow"}'
curl "http://127.0.0.1:8000/api/review?week=true"
curl "http://127.0.0.1:8000/api/review?month=2026-07&project=research"
curl "http://127.0.0.1:8000/api/review?from=2026-06-29&to=2026-07-05"
```

`POST /api/status` は、既存のWeb revision/CAS判定を維持し、共有ファイルロックの
内側で状態変換から保存まで実行します。成功時（同一状態のno-opを含む`201`）は
`closed`、`opened`、`unchanged`、`path`と、保存したrevisionを
`ETag` / `X-Lifetxt-Revision`に返します。同一状態の再指定では元の開始時刻を保ち、
`force:true`では再開始、`end:true`では対象personのopenレコードを終了するだけです。
他のレコード・ID・UTF-8 BOM・改行形式を保持します。`observe`の既存legacy fallbackと
`required`モードは変更しません。revision取得済みのクライアントは、読み取ったrevisionを
`If-Match`に指定してください。

更新競合は`409 CONFLICT`、ロック待ちタイムアウトは`503 LOCK_TIMEOUT`、
Status mutation内の読み書き失敗は`500 IO_ERROR`、life.txtのパース失敗は`400`です。
自動再試行は行いません。再読込して現在の状態を確認し、明示的に再操作してください。
特にI/Oエラーでは保存結果が確定できない場合があります。Status成功とmutationの
競合・ロック・I/O応答には`Cache-Control: no-store`を付けます。
共有ロックに従う書き込みは直列化し、ロックを無視する外部編集については置換前と
保存後の内容ハッシュを検査します。共有mutation契約と同様、任意の外部エディターに
対してOSレベルの排他ロックを提供するものではありません。

`GET /api/review` は CLI `review` コマンド・MCP `get_review` tool と同じ
report を返します: `completed_tasks` / `open_tasks` の件数、`completed`
一覧(title、done 日付、project、id)、habit ごとの達成率、抜粋付き journal
一覧、`mood_trend`、`elapsed_by_project` 集計。範囲指定は CLI と同じ優先順で
`week=true`、`month=YYYY-MM`、`from`/`to`(default は今週の開始日と今日)を
解釈し、不正な値には `400` を返します。

## GUI

ブラウザGUIは以下に対応します。

- item 一覧と filter
- line、time、title、type、status、source による item 並び替え
- URL parameter による filter、順序、件数、view 指定
- 上部の **今日**、**アイテム**、**ダッシュボード** から主要な画面を開けます。
  **Calendar**、**Agenda**、**Focus**、**Review**、**Graph** などは
  **機能一覧**にあります。
- Dashboard view: クリック可能な KPI tile(open / due today / overdue /
  blocked / 直近完了数)、今日の agenda、要対応一覧、14日間の完了 chart、
  project 別進捗。`web.dashboard.cards` と `web.dashboard.limits` で
  card の表示/非表示、順序、件数上限を設定可能
- Focus view: overdue・今日期限・進行中の作業 item をワンクリック done
  (undo 付き)で処理。今日の timed event、`at:`/`on:` が今日の reminder、
  日付なしの「anytime」reminder も表示し、quick-add 入力から `due:` 今日の
  task を view を離れずに追加可能
- Review view: `GET /api/review` を使い、今週 / 先週 / 今月 / 先月 preset、
  project filter、custom from/to date、`id:` がある完了 task のクリック詳細表示、
  Markdown copy に対応。CLI の weekly-review workflow をブラウザで扱える
- Calendar view は **Day / Week / Month** の3モード。Day と Week は時間グリッド
  (時間軸、長さに応じたブロック、重なる予定の横並び、終日行、現在時刻線)で、
  Timeline view は Calendar に統合され `?view=timeline` は Calendar の Day へ
  リダイレクトする。Month は複数日 record を連続バーで表示し、`+N more` は
  ポップオーバーで開く。色は record の `project` に従う。直接操作(マウス/ペン、
  タッチは長押し)はエディタと同じリビジョン保護付き保存を使う:空き時間を
  ドラッグで作成(複数の日の列にまたがれば日またぎの時刻付き予定、終日行や Month の日付セルを
  ドラッグすれば終日/複数日の終日予定)、ブロックをドラッグで移動(別の日へも可)、下端で終了時刻を
  変更、Month や終日行のチップ/バーを別の日へドラッグ。複数日 record は全体が
  移動し、日付のみ(`on`/`due`/`do`)は日単位で移動する。繰り返し record は全回に
  適用されるため確認が出る(`BYDAY`/`BYMONTHDAY` のルールはエディタで編集)。
  読み取り専用 record は移動できず理由を表示する。Esc でキャンセル、
  リビジョン競合時は再読込してメッセージを表示する。
  以下は月または単一週のグリッドに agenda record(繰り返し
  occurrence の展開を含む)を該当日へ配置。各セルは先頭数件を表示し
  `+N more` で残りを展開、type と overdue/due-soon で色分け、today を強調、
  日別件数を表示。entry クリックで record detail modal、日付番号クリックで
  その日を Agenda で開く。Prev/Next/Today と Month/Week 切り替えはキー操作
  (`,` `.` で前後の期間、`t` で today、`m` でモード切替)に対応し、
  `?view=calendar&calmode=day|week|month&cal=YYYY-MM-DD`(キー `d` `w` `m`)として URL に保存される。
  週の先頭曜日は `web.week_start`(既定 `monday`、`sunday` も可)に従う
- Team view: 在席ボード。人ごとの最新 status record(色付き presence dot と
  state badge)、その人宛ての open message、assignee としての open/overdue
  件数を 1 枚の card に集約 — `?view=team&refresh=60` と fullscreen の
  組み合わせで壁掛けディスプレイに向く
- Status / Team view の色付き在席インジケーター: state 値を dot と badge の
  色に対応付け(available/free/online → 緑、busy/meeting → 赤、focus/dnd →
  紫、away/lunch → 黄、out/offline や終了済み → グレー枠、その他 → 青)。
  state のテキストも常に表示するため、色だけに依存しない
- fullscreen 切り替え(header の ⛶ ボタン、`f` キー、command palette):
  ブラウザの Fullscreen API を使用し、kiosk / display mode と組み合わせて
  常時表示画面に使える
- Display workspace tab と command palette action。常時表示向けに編集UIを隠し、
  Exit Display ボタンだけを残す。light theme では明るい常時表示palette、dark theme
  では暗色paletteを使い、ブラウザの戻る/進むによる URL 状態にも追従する
- blocked filter 付きの agenda 表示
- active な status / presence 表示
- Message 通知候補と browser notification
- repeat から生成された agenda occurrence の badge 表示
- record detail modal 内の Message thread 表示
- record detail modal からの Message thread 返信
- Help / Git / Undo history / record detail / record editor の keyboard-trapped modal
- fuzzy command palette(action、view 切替、最近開いた record)
- `parent:` / `ref:` / `depends_on:` / `blocks:` / `related:` / `duplicate_of:` / `replaced_by:` の Graph 表示
- sanitized Markdown title / body / note preview の描画
- title、detail、body/note preview の検索語 highlight
- 中央の record editor modal での item 作成(`＋ New` または `n`)。New ボタンと
  editor の Status / Type / Title / Details には viewport 内に収まる hover/focus help を表示
- raw life.txt 行を server parser で解析して preview してから editor へ取り込み
- 編集可能な item の選択と保存
- 編集可能な item 行の削除
- browser session 内の直近5件の undo history。command palette の
  `Show undo history` から表示

編集可能なのは書き込み先ファイル由来の item です。
`.generated/google_calendar.life.txt` など生成ファイル由来の item は read-only として
表示します。

選択したビューがメイン領域に表示されます。**作成**でレコードエディターを開き、
既存のレコードを選ぶと詳細が開きます。

### JSON 値と着手条件

レコードエディターまたは Drawer の編集で「詳細」を開き、フィールドを１行ずつ入力します。複数のタグは `tag:json<< ["work","calls"] >>`、`id:review` の項目の完了を待つ場合は `requires:review=done` と書けます。JSON ブロック内は改行できます。Agenda では「条件待ち」と「判定不能」を区別します。

### Beginner Authoring Mode

record editor の Type / Status field は既定で Format 1.0 の全値を表示します
(Full mode)。editor 上部の「Hide advanced options」/「Show advanced options」
button で **Beginner mode** を切り替えられます。Beginner mode ではこの2つの
select を [Beginner / Minimal Profile](./getting-started.md) の subset
（`T`/`E`/`N` type、`[ ]`/`[x]`/`[N]` status）へ絞り込みます。この vocabulary
は `lifetxt/beginner_profile.py`（`GET /api/beginner-profile` としても公開）と
完全に同じものを再利用しており、Web 側で別に定義し直してはいません。

これは表示上の機能のみであり、Format・parser・データを変更しません。
Beginner mode 中でも、既存 record が beginner subset 外の Type/Status
（例えば `D` の deadline や `[/]` の in-progress）を持つ場合、その値は常に
表示・選択された状態を保ちます。silently に隠したり、破棄したり、書き換えたり
することはありません。設定は browser ごとに記憶され（他の device や閲覧者とは
共有されません）、既定は Full mode のため、明示的に切り替えるまで既存ユーザーの
挙動は変わりません。

type `S` を選ぶと、共有の標準 presence state を selector から選べます。
標準外の `state:` は **Custom…** を選んでそのまま入力でき、既存の custom 値も
編集時に変更されず再表示されます。これは workflow status (`[ ]`、`[/]`、`[x]` 等)
とは別の入力欄です。

### レコードエディターで習慣のきっかけと最小版を設定する

新規レコードの種類に「習慣（H）」を選びます。Beginner modeで新規作成する
場合は、詳細オプションを表示すると選べます。既存の習慣はItemsの行を右クリックして
「編集」を選びます。「きっかけ」に「朝食の後」、
「最小版」に「単語を1つだけ確認する」などを入力して保存すると、Day Plannerの
習慣カードに表示されます。片方だけでも設定でき、削除するときは入力欄を空にして保存します。

## Web UI configuration

`/api/config` は browser に公開してよい `web.*` 設定だけを返します。GUI は
起動時に以下のような値を読み取り、見た目と Dashboard を調整します。

```json
{
  "web": {
    "theme": {
      "accent": "#0e7a65",
      "accent_hover": "#0a6252",
      "accent_soft": "#e0f0ea",
      "accent_ink": "#ffffff"
    },
    "dashboard": {
      "cards": ["today", "needs_attention", "completions", "projects"],
      "limits": {"today": 7, "needs_attention": 7, "projects": 7}
    }
  }
}
```

theme token 名は CSS 変数名から先頭の `--` を除いたものです。例:
`bg`、`panel`、`panel_2`、`soft`、`ink`、`muted`、`line`、
`line_strong`、`accent`、`accent_hover`、`accent_soft`、`accent_ink`、
`danger`、`warn`、`ok`、`info`、`violet`、`shadow_1`、`shadow_2`、
`shadow_3`、`r_sm`、`r_md`、`r_lg` と各 semantic `*_soft` token。
flat な config generator 向けに `"theme.accent"` や `"dashboard.cards"` の
ような dotted key も利用できます。

## 補完

テキスト入力欄では、ファイル内で既に使っている値が補完されます。
`project:research` の隣に `project:reserach` を作ってしまう事故を防げます。
候補は shell completion script・TUI・MCP の `complete` tool と同じ層から
取得するため、すべての面で一致します。

quick-add bar はトークンごとに補完します:

| 入力 | 補完対象 |
|---|---|
| `@` | project |
| `#` | tag |
| `!` | priority |
| `^` | 日付語（`tomorrow`、`next_friday`、`+3d`） |
| `KEY:` | その key の値。例えば `assignee:` は人名 |
| title の後の裸の語 | detail の key 名 |

presence bar では presence state を、レコード編集の Details 欄でも補完します。

キー操作: `↑`/`↓` で移動、`Tab` または `Enter` で確定、`Esc` で閉じる、
`Ctrl+Space` で入力を増やさずに候補を要求。スマートフォンではタップで確定できます。
`Enter` は bar の送信ではなく候補の確定に使われるため、入力途中の語が
誤って登録されることはありません。

### `GET /api/complete`

上記の裏側にある endpoint です。単体でも利用できます:

```bash
curl 'http://127.0.0.1:8000/api/complete?kind=project&prefix=re&limit=10'
```

```json
{"kind": "project", "prefix": "re", "candidates": ["research"]}
```

| parameter | 意味 |
|---|---|
| `kind` | `state`、`project`、`tag`、`person`、`id`、`type`、`status`、`context`、`priority`、`key`、`team`、`service`、`channel` |
| `prefix` | 任意の絞り込み。前方一致が部分一致より上位 |
| `limit` | 最大件数。200 に制限（既定 20） |

`person` は `person:`・`owner:`・`assignee:`・`attendee:`・`sender:`・
`recipient:`・`user:` をまとめて対象にします。`state` と `priority` は
文書化された値を先に並べ、その後にファイル固有の値を続けます。未知の `kind` は
対応一覧を添えて 400 を返します。

## 表示言語

GUI は英語を原文とし、翻訳はブラウザ側で行います。セッションごとに切り替える
場合は `?lang=ja`、workspace の既定にする場合は `.lifetxt.json` の
`web.language` を設定します。

```json
{"web": {"language": "ja"}}
```

`?lang=` は config の値より優先されるため、共有 config でも `?lang=en` で
英語表示に戻せます。未対応の値を指定した場合は英語になります。

翻訳対象は次の 2 つの規則で決まります。

- **UI の chrome は翻訳されます。** button、tab、view の説明文、keyboard help
  の行、select の選択肢に加えて、その `title` / `placeholder` / `aria-label`
  attribute も対象です。`View all 63 (55 more)`、`Open 2026-07-20 in Agenda`、
  `3d overdue` のように値を含む label は pattern で照合するため、数値や日付は
  そのまま保持されます。
- **レコードは翻訳されません。** title、details、project、tag、人名は
  `life.txt` の内容そのものなので、そのまま表示されます。`Done` という名前の
  タスクは `Done` のままで、status 語の訳語に書き換えられることはありません。

view は非同期に描画されるため、新しく描画された内容も監視して随時翻訳します。
view の切り替え、更新、カレンダーの前後移動を行っても英語が残りません。

## URL parameter

GUI は読み込み時に query parameter を読みます。bookmark、常時表示ディスプレイ、
固定viewの共有に使えます。

例:

```txt
http://127.0.0.1:8000/?kind=T&open_only=true&sort=time&order=asc
http://127.0.0.1:8000/?view=dashboard&refresh=60
http://127.0.0.1:8000/?view=agenda&around=now&window=1d
http://127.0.0.1:8000/?view=calendar&calmode=week&refresh=120
http://127.0.0.1:8000/?view=focus&theme=dark
http://127.0.0.1:8000/?mode=display&window=12h&sort=time&order=asc&limit=20&refresh=60
http://127.0.0.1:8000/?mode=display&type=S&person=self&refresh=30
```

対応parameter:

| Parameter | 意味 |
|---|---|
| `view=today\|dashboard\|agenda\|calendar\|focus\|matrix\|review\|messages\|team\|status\|notifications\|stats\|graph` | 全画面 view を開く。`view=messages` は type `M` を default filter にする |
| `view=timeline` | 今日の Calendar Day を開く互換用の指定 |
| `mode=display` または `view=display` | 常時表示mode。編集UIを隠し、自動更新を有効化 |
| `mode=kiosk` または `view=kiosk` | 常時表示向け kiosk board。auto-scroll と card grid を使う |
| `preset=NAME` | config `views.NAME` のURL parameterを適用 |
| `workspace=agenda\|status\|notifications\|stats\|graph` | `view=...` の旧alias。`workspace=new` は record editor modal を開く |
| `refresh=SECONDS` | 自動更新間隔。display mode の既定値は 60 秒 |
| `kind=E` または `type=E` | life.txt type で filter |
| `text=VALUE` または `q=VALUE` | title、元行、detail 値を検索 |
| `fuzzy=true` | `text`/`q` を完全な部分一致だけでなく、小さな typo・編集距離の範囲でも一致させる。opt-in、Unicode 正規化済み |
| `open_only=true` または `open=true` | 未完了 workflow item のみ |
| `status=todo` | status または status alias で filter |
| `project=VALUE`、`tag=VALUE`、`tag_all=VALUE`、`exclude_tag=VALUE` | project / tag で filter |
| `user=VALUE`、`team=VALUE`、`person=VALUE` | user / team / presence target で filter |
| `owner=VALUE`、`assignee=VALUE`、`attendee=VALUE` | people detail で filter |
| `sender=VALUE`、`recipient=VALUE` | message detail で filter |
| `sort=line\|time\|title\|type\|status\|source` | item 並び替え key |
| `order=asc\|desc` | item 並び順 |
| `limit=N` | item と agenda の表示件数上限 |
| `around=now`、`window=1d` | agenda 範囲 |
| `from=YYYY-MM-DD`、`to=YYYY-MM-DD` | agenda 範囲 |
| `calmode=day\|week\|month` | `view=calendar` 時の Calendar モード。Day/Week/Month ボタンで更新 |
| `cal=YYYY-MM-DD` | 表示中の Calendar 期間の基準日。Prev/Next/Today 操作で更新 |
| `after=VALUE`、`before=VALUE` | item の時刻filter |
| `notify_refresh=SECONDS` | 通知 polling 間隔 |
| `notify_lookahead=DURATION` | 通知の future lookahead |
| `kiosk_cols=N` | kiosk card の固定列数。最大 8 |
| `kiosk_filter=kind:T,status:[/]` | kiosk mode 専用の compact filter |
| `kiosk_title=TEXT` | kiosk mode 時だけ表示する header title |
| `theme=dark` または `theme=light` | theme を強制。`localStorage` を設定できない kiosk / 常時表示ディスプレイ向け |
| `lang=ja` または `lang=en` | 表示言語。config の `web.language` より優先。レコードは翻訳されません |
| `graph_root=ID`、`graph_depth=N` | Graph panel の初期 root/depth |
| `id=VALUE` | 正規の `id:` で解決される record detail drawer を直接開く。REST API の `GET /api/items/{id}` と同じ resolver を使用 (#837/#838)。未知の ID は他の record を静かに開くのではなく、明確な not-found 表示になる |
| `line=N` | 1-based の行番号で record detail drawer を直接開く。`id:` を持たない record の fallback deep link として自動的に使われる |

### レコードのディープリンク

`http://127.0.0.1:8000/?id=task-001` を開くと、アプリの読み込み完了後に
その record の detail drawer が自動的に開く。`GET /api/items/task-001` と
同じ正規 ID 検索を使用する。通常の UI から record を開く（行をクリック、
command palette、blocker/dependency へのジャンプなど）と URL が
`?id=<id>` に更新されるため、bookmark や共有ができる。drawer を閉じると
parameter は削除される。`id:` を持たない record は `?line=N` に fallback
する（この値は上の行が変わるとずれる。編集後も有効なリンクにしたい場合は
`id:` detail を追加すること）。Browser の Back/Forward は通常の navigation
が作ったのと同じ drawer 状態間を移動する。

Record detail drawer の **Share** ボタンは、この同じ URL（現在の
origin、無関係な既存 query parameter を保持したまま、`id`/`line` を開いて
いる record に設定したもの）を clipboard へコピーする。

正規 ID を持つ record では、**Stable link** がホスト非依存の別形式
（例: `lifetxt://item/task-001`）をコピーする。この値に Web origin、port、
deployment path、credential は含まれない。成功・失敗は **Share** と同じ
toast で表示され、keyboard でも操作できる。正規 ID がない場合は無効になる。

特定のデプロイメントの host/port を埋め込みたくない参照向けに、同じ
識別子のホスト非依存な形式である `lifetxt://item/<id>` も利用できる。
詳細は [Item Links](item-links.md) (#840) を参照。

## Command Palette

`Ctrl+K` で Command Palette を開けます。fuzzy matching、recently opened records、
view 切り替え(`Go to Dashboard` など)、quick-add、export、theme toggle、
kiosk mode、agenda blocked filter の切り替えに対応しています。

### スマートフォンでの利用

ブラウザ UI はデスクトップだけでなくタッチ操作にも対応しています。

**record の選択。** タッチデバイスでは checkbox が常に表示されます。
デスクトップでは hover 時に表示されますが、指では hover できないため、
この対応がないと何も選択できず、一括操作も slash command も対象を持てません。
checkbox をタップすると選択され、一括操作の toolbar が画面下部の
親指が届く位置に固定表示されます。

**⌘ ボタン。** スマートフォンには `Ctrl+K`、`n`、`q`、`x` が存在しないため、
右下のフローティングボタンから同じ入口をまとめて開けます。
command、クイック追加、新規 record、status 設定、再読み込みが並び、
「Commands」は palette を `/` 入力済みの状態で開きます。

**レイアウト。** 要素が多い行（toolbar、view tab、filter）は
全幅ボタンが縦に積み上がる代わりに横スクロールします。
ページ自体が横に動くことはありません。
dialog と record 詳細は中央の箱ではなくボトムシートとして開きます。

**細部。** 小さい画面では入力欄を 16px にしています。
iOS Safari はこれより小さい入力欄に focus すると拡大し、元に戻さないためです。
タッチ対象は最低 44px を確保しています。
固定要素は `env(safe-area-inset-*)` でノッチとホームインジケータを避け、
全画面高の要素は `dvh` を使うため、URL バーの伸縮で内容が隠れません。

デスクトップの表示は変わりません。
フローティングボタンは非表示、一括操作 toolbar は通常配置、dialog は中央のままです。

### slash command

`Ctrl+K` を押して `/` を入力すると、TUI と同じ command を実行できます。
catalog は `/api/commands` から取得され、TUI の command registry を元に生成されるため、
command 名・別名・意味は両者で完全に一致します。

```
/done                 選択した record を完了
/status active        選択に status を設定
/set owner dana       選択に任意の detail を設定
/due +3d              共有の日付トークンで due: を設定
/assign carol         assignee: を設定
/add Buy milk @home   記号記法付きでキャプチャ
/state focus          直前の status を閉じて presence を記録
/timer start          選択 record で共有 timer を開始
/project work         project で filter
/export csv           現在の表示を書き出し
```

command は**チェックボックスの選択**に対して実行され、
何も選択していない場合は現在選択中の record が対象になります。
`/mark all` と `/mark none` で選択を操作でき、`x` で 1 行ずつ切り替えられます。

端末でしか意味を持たない command (`/edit`、`/quit`、`/limit`、`/window`、`/undo`) も
「Terminal only」として一覧に残り、ブラウザでの代替手段を短く説明します。
隠してしまうより分かりやすいためです。

Enter を押したときは引数が保持されるため、
palette が別の行を強調していても `/due tomorrow` は引数付きで実行されます。
日付トークンはサーバ側で解決されるため、`tomorrow`、`monday`、`+3d` は
ブラウザ・TUI・CLI で同じ意味になります。

### クイック追加の省略記法と presence

クイック追加の入力欄は、`[` で始まる完全な life.txt 行と、
キャプチャ記号を含む plain text の両方を受け付けます。

token、escape、validation、surface差異の完全な契約は
[Quick capture と省略記法](./quick-capture.md)を参照してください。

```
Buy milk @home #errand !high ^tomorrow
```

`@` は `project:`、`#` は `tag:`、`!` は `priority:`、`^` は共有の相対日付トークン
(`today`、`tomorrow`、曜日名、`+3d`) を使って `due:` を設定します。
入力欄の下に実際に書き込まれる内容がリアルタイムで表示されます。
展開はサーバ側で行われるため `lifetxt quick` と挙動がずれることはありません。

`p` で Quick Status バーを開きます。共通の状態を selector から選ぶか、**Custom…**
を選んで任意の状態を入力します。activity/title 欄は任意で、`focus` を選択して
`Deep work` と入力すると、従来の `focus Deep work` と同じ内容になります。
Custom 状態欄または activity/title 欄で Enter を押すか `Set` を選ぶと記録され、
直前の open な status は同じ request 内で閉じられます。**Custom…** から別の状態へ
切り替えて戻っても、送信に成功するまでは入力した Custom 状態が保持されます。
`End` は状態の選択や入力を必要とせず、新しい status を開かずに現在の status を
閉じます。すでに開いている状態と同じ状態を指定した場合は何も書き込まず、その旨を
表示します。どちらも command palette の `Set status` / `End status` からも実行できます。


browser 側の「Save View」機能はありません。共有したい view はそのまま URL として
共有でき(filter、sort、view 選択はすべて query string に反映されます)、再利用する
preset は config `views.NAME` に定義して `?preset=NAME` で適用します。

## ブラウザ・デスクトップ通知

**機能一覧 → チームと通知 → 通知**を開き、**自動通知**をオンにします。
ブラウザではサイトの通知を許可してください。**テスト通知を送る**で端末への配信を確認できます。
一覧の**再送**はその発生回を端末に再送します。自動通知をオフにしていても、テストと再送は使えます。

ブラウザ通知には HTTPS またはローカルの信頼できる接続先と、ページ通知に対応したブラウザが必要です。
受信するにはタブを開いたままにします。デスクトップ版は最小化中もアプリを開いている間は OS 通知を送ります。
デスクトップのバナーは汎用の文面で、詳細は通知一覧で確認できます。
自動通知の設定はブラウザのサイトごと、またはデスクトップアプリごとに保存されます。

通知許可が blocked の場合、JavaScript から再許可ダイアログを出すことはできません。
その場合は panel に browser の site settings から通知を許可し直す案内を表示します。

email 配信は browser ではなく CLI watcher が担当します:
`python -m lifetxt notify life.txt --watch --email --email-to me@example.com`。
SMTP host/user/password は `notifications.email.*` が指す環境変数から読みます。

## Graph と Message thread

Graph workspace panel は `/api/graph` を読み、外部ライブラリなしの SVG graph として表示します。
node をクリックすると該当 record を detail modal で開けます。modal 内にも選択 item の
小さな依存 graph を表示します。modal graph は depth 2 の subgraph を読み込むため、
間接的な blocker や related record も modal 内で確認できます。

Graph の **関係を一覧で表示** を開くと、参照元 → 関係の種類 → 参照先の順に読めます。
項目のボタンはキーボードで操作でき、詳細が開きます。**タイトルまたはIDで絞り込み**では、
読み込んだ関係の参照元・参照先を検索し、一致した関係の先頭100件まで表示します。
入力を空にすると一覧が元に戻ります。グラフの別の範囲を検索するには起点 ID と深さを変更します。

レイアウトの横にある **関係ラベル** の **自動** では、ノードや他のラベルに重なる
線のラベルを間引きます。必要に応じて **すべて表示** または **非表示** を選べます。
表示の選択はSVG・PNGの出力にも反映されます。

`/api/graph` の `relations` / `include_temporal` query parameter（上の route 表を参照）は、
まだ panel の UI control としては未提供です。endpoint を直接呼び出せば、relation 種別での
絞り込みや root の temporal neighbor 重ね合わせを利用できます。

Message item (`type:M`) で `id:` がある場合、detail modal に thread section を表示します。
modal には返信 form も表示されます。返信は root message の `id:` を `parent:` に
持つ record として扱います。

## Native Timeline Explorer

item detail drawer の Native Timeline セクション（#769）は、`GET
/api/native-timeline/{id}` が返す既存の `temporal-timeline-v1` 結果
（#762）を、単なる event の一覧ではなく、視覚的にグループ化された
scannable な履歴表示へと変換します。この panel は既存の結果に対する
純粋な表示層であり、JavaScript 側で history record を parse したり、
順序や completeness を再計算したりすることはありません。

- event は日単位でグループ化され、新しい順に表示されます。各 event
  には record 種別（item lifecycle / progress / ticket / time entry）
  を示す marker と短い label が付きます。
- 既知の transition payload（status/progress/schedule の変更、および
  relation の `added`/`removed`）はコンパクトな `before → after` 表示
  になります。それ以外の payload field はすべて、展開可能な
  「Details」内にテキストの key/value として表示され、transaction id
  と source revision も併記されます。
- completeness badge（「Complete history」/「Partial / limited
  history」）と、limitations・invalid event 数・diagnostics は filter
  control のすぐ下に目立つ形で表示され、完全な履歴と誤認されることは
  ありません。
- 有効な整数パーセントの `progress:` event が十分な数ある場合、label
  の隣に小さな bounded trend bar を表示します。正確な数値は常にテキ
  ストとして併記されるため、trend はあくまで補助的な表示です。
- `since` / `until` / `event` / `limit` の filter 入力は、REST route
  や TUI `/timeline` command が既に受け付けているものと同じ query
  parameter にそのまま委譲します。第二の filtering engine はありませ
  ん。
- panel はキーボード操作可能（標準の `<input>`/`<button>`/`<details>`
  要素のみを使用）で、色だけに依存した情報表示はありません。あらゆる
  transition・coverage 状態・warning にはテキストの label が伴います。

これは既存の #762 Web UI/API 基盤を拡張したものであり、
`/api/native-timeline/{id}` 自体の契約・filter・後方互換性は変更さ
れていません。

## 文脈に応じた関連 item 作成

record detail drawer の `Edit` の隣にある `+ Related` button（#770）を
使うと、現在開いている record への relation を提案済みの状態で新規
record を作成できます。押すと dialog が開き、説明付きの選択肢から relation
（初期選択の `related`、`parent`、`ref` -- いずれも Format が既に定義して
いる field）を選びます。pointer か矢印 key で選んで **次へ** を押します。
**キャンセル** や Escape では開いている record は変わりません。その後、通常の「New Record」editor が開き、その relation と、
開いている record が `project:` を持っていればその値も、details の
plain text 欄に完全に編集可能な行として prefill されます。作成される
のはユーザーが prefill された内容を確認し **Create** を押した後だけ
で、prefill された行の削除・変更は他の detail 行の編集と同じです。
`id:` を持たない record は relation の対象にできず、その場合は何かを
代わりに黙って提案するのではなく、button 側でその旨を報告します。

Dashboard の Projects card の各 project 行にも小さな `+` button があ
り、これを押すと `project:` のみが prefill された同じ「New Record」
editor が開き、その project 内に直接新規 record を作成できます。

どちらの入口も既存の `POST /api/items` 作成 route をそのまま再利用し
ます。文脈に応じた作成は第二の作成 engine ではなく、文脈が選択されて
いない通常の `+ New` の挙動には影響しません。

Dashboard の **Projects** カードでプロジェクト名を選ぶと、そのプロジェクトで
絞り込んだ **Items** を開きます。タグや検索文字列などの既存URL条件、言語、テーマは
保持し、開いていたレコードの詳細指定は解除します。通常のリンクなので、Tab/Enter、
新規タブ、ブラウザの「戻る」を利用できます。隣の `+` は引き続き新規作成用です。

## Chart

Chart endpoint は browser 描画用に安定した `labels` と `datasets` 配列を返します。
`GET /api/chart/elapsed` は `from`、`to`、`project`、`group` などの実用的な
filter を受け付けます。

`group=daily`、`weekly`、`monthly` を指定すると、他のグラフと同じworkspace記録日で
プロジェクト別・期間別の推移を返します。日付なしの時間は末尾の「日付なし」欄に表示します。
`group`を省略した場合は、既存API利用者向けに従来のプロジェクト合計を返します。
Timer作業時間はTask上の `elapsed:` を集計し、重複する `source:task` のfocus-history記録は
再計上しません。Pomodoroのfocus_session記録は集計に含めます。

```sh
curl "http://127.0.0.1:8000/api/chart/elapsed?from=2026-06-01&to=2026-06-30&project=research"
```

## Display mode

補足:

- Display mode / Kiosk mode は URL 状態に追従します。ブラウザの戻る/進む操作で mode が外れた場合、専用 CSS、時計、auto-scroll、Exit ボタンも解除されます。
- `display_title=TEXT` を付けると、Display mode 中だけ subtitle を差し替えられます。
- Header button、workspace tab、カレンダーの操作ボタン、sort/group/export、record editor には viewport-aware な hover/focus help が表示されます。

Display mode は常時表示ディスプレイ向けです。read-only 表示にし、文字を大きくし、
editor と filter controls を隠し、自動更新します。

推奨例:

```txt
/?mode=display&around=now&window=8h&sort=time&order=asc&limit=20
/?mode=display&kind=T&open_only=true&sort=time&order=asc&refresh=120
/?mode=display&type=S&active=true&refresh=30
/?mode=kiosk&kiosk_cols=3&kiosk_filter=kind:T,status:[ ]&kiosk_title=Today&refresh=60
/?view=messages&recipient=self&open_only=true
/?view=status&active=true
/?preset=my_messages
```

Kiosk mode は共有ディスプレイや常時表示ディスプレイ向けです。editor controls を隠し、
item grid を auto-scroll します。`kiosk_cols` で列数を固定し、`kiosk_filter` で
表示専用の短い filter を指定できます。config `views` の named preset からもこれらを
設定できます。auto-refresh で新規または変更された record が入った場合、kiosk mode は
変更された card だけを短時間強調表示します。

config の `sync_ics.generated_paths` または `sync_ics.output` に含まれるファイルは
API response で `generated: true` になり、GUIではread-onlyとして扱われます。

## Message API Details

Message type (`M`) は main REST API table の endpoint に加え、以下のような
message-oriented payload と filter を使えます。

| Method | Path | 目的 |
|---|---|---|
| `GET` | `/api/messages` | type `M` message item を一覧表示 |
| `POST` | `/api/messages` | message-oriented payload から type `M` item を追記 |

例:

```sh
curl "http://127.0.0.1:8000/api/messages?recipient=alice&open_only=true"
```

payload 例:

```json
{
  "title": "Review slides",
  "sender": "self",
  "recipients": ["alice", "bob"],
  "notify_at": "2026-06-06T09:00",
  "channel": "teams"
}
```

GUI と `/api/items`、`/api/agenda` では `sender=VALUE` と `recipient=VALUE` の URL parameter でも絞り込めます。

## ID / Thread / Notification Notes

主要 endpoint は main REST API table に含まれています。この節では、ID 操作、
thread、notification の実用上の注意点をまとめます。

| Method | Path | 目的 |
|---|---|---|
| `GET` | `/api/config` | Web UI が使う公開設定を返す |
| `GET` | `/api/items/id/{id}` | `id:` で item を取得 |
| `PUT` | `/api/items/id/{id}` | writable file 内の `id:` 一致 item を更新 |
| `DELETE` | `/api/items/id/{id}` | writable file 内の `id:` 一致 item を削除 |
| `GET` | `/api/messages/id/{id}` | `id:` で Message を取得 |
| `PUT` | `/api/messages/id/{id}` | `id:` で Message を更新 |
| `DELETE` | `/api/messages/id/{id}` | `id:` で Message を削除 |
| `POST` | `/api/messages/id/{id}/ack` | writable file 内の Message に `ack:` を設定 |
| `POST` | `/api/messages/id/{id}/snooze` | writable file 内の Message に `snooze_until:` を設定 |
| `GET` | `/api/messages/thread/{id}` | `id:` または `parent:` が一致する Message thread を取得 |
| `POST` | `/api/messages/id/{id}/reply` | `parent:{id}` を持つ返信 Message を作成 |
| `GET` | `/api/notifications` | `notify_at:` または `notify_from/to:` に基づく通知候補を取得 |

config で `ids.auto: true` の場合、`POST /api/items`、`POST /api/messages`、
`POST /api/messages/id/{id}/reply` は payload に `id:` がないとき自動付与します。
採番前に読み込み対象の全ファイルと writable file を走査するため、複数 `life.txt` 構成でも既存IDとの衝突を避けます。
重複IDは item list response の diagnostics で warning `W213` として報告されます。
id-based operation は曖昧なIDを拒否します。

通知画面は `/api/notifications` を定期確認します。対象は type `M`、open workflow status、`recipient:` が現在ユーザに一致する item です。
`ack:` がある Message と、未来の `snooze_until:` がある Message は通知対象から外れます。
通知パネルの `Ack` / `Snooze ...` は writable file の対象 Message を更新します。
Snooze duration は `notifications.snooze_default` で指定できます。

## Link API Details

`GET /api/links` は `parent:`、`ref:`、`depends_on:`、`blocks:`、`related:`、`duplicate_of:`、`replaced_by:` の ID 参照を一覧表示します。

```sh
curl "http://127.0.0.1:8000/api/links"
curl "http://127.0.0.1:8000/api/links?id=task_001&direction=incoming"
curl "http://127.0.0.1:8000/api/links?relation=depends_on,blocks"
```

query parameter:

| Parameter | 意味 |
|---|---|
| `id` | 指定 ID に接続する link だけを表示 |
| `direction=incoming\|outgoing\|both` | `id` 指定時の方向 |
| `limit` | 最大件数 |

### port を bind できない場合

`serve` がすぐ終了する場合、port を bind できていません。
`lifetxt` は起動前に確認し、原因を明示します。

```
ERROR: Cannot bind 127.0.0.1:8000 ([WinError 10013] ...).
Windows is reserving that port, so nothing can bind it even though nothing is listening.
```

**Windows の予約 port。** Hyper-V、WSL、Docker は port の範囲を予約します。
予約された port は誰も listen していなくても bind できないため、
`netstat` では何も見えず原因が分かりにくくなります。
予約範囲は次で確認できます。

```powershell
netsh interface ipv4 show excludedportrange protocol=tcp
```

port 8000 は予約範囲に入っていることがよくあります。範囲外で起動してください。

```sh
lifetxt serve life.txt --port 8080
```

毎回指定しなくて済むよう config に既定値を設定することもできます。

```json
{ "web": { "port": 8080 } }
```

**port が使用中の場合。** 別のプロセスが掴んでいます。
そのプロセスを止めるか、別の port を使ってください。

**1024 未満の port。** macOS や Linux では管理者権限が必要です。
1024 より大きい port を使ってください。

## 最近の Web 互換メモ

この節は英語版の追加内容に合わせた要約です。

- Web Agenda は CLI の agenda と同じ日付範囲、timezone、繰り返し展開の考え方を使います。複数日にまたがる item や RRULE の occurrence は、表示範囲に含まれる日だけに展開されます。
- Dashboard、Items、Team などの各表示は、同じ parse 結果と link graph を共有します。`duplicate_of:`、`replaced_by:`、`depends_on:`、`blocks:` の関係は Link API と GUI の両方で確認できます。
- 古い Calendar 連携の説明は、実装済み機能として扱いません。現在の Web 画面で確認できるのは、life.txt ファイルから読み込んだ item、通知、リンク、補完、MCP/REST API です。
- `/api/items`、`/api/agenda`、`/api/links` は UI と同じ workspace 解決を使います。設定や入力ファイルを切り替えた場合は、Web UI の表示と言語設定も同じ対象を見ていることを確認します。

## 初心者向けの使い方

まず「Today」で今必要なことを確認し、「Items」で記録を探し、「Create」
からタスク・イベント・メモを追加します。空の画面ではデータがない場合と
検索結果がない場合を区別して、次に行える安全な操作を示します。「機能一覧」を開くと、用途別に画面を選べます。
「予定と計画」では、Calendarで月・週の予定を見たり、Agendaで日付順の
一覧を見たり、Plannerで一日の計画や習慣を記録したりできます。

書き込み可能で項目一覧が空の場合は、**最初のタスクを作成**を選びます。
タイトルを入力して**作成**し、一覧に追加されたタスクを開いて完了にできます。
期限などを設定する場合は、作成前に**すべての入力欄を表示**を選びます。

通常の **作成**（スマートフォンではメニューの **新規レコード**）では、
タスクのタイトルと任意の期限を入力できます。予定やメモを作る場合や、
種類・状態・詳細を設定する場合は、**すべての入力欄を表示**を選びます。

### Personal Context のオンボーディング

**機能一覧 → 記録と整理 → Personal Context** から、現在の `person:self` の事実を確認したり、
明示的なコンテキストを追加したりできます。Profile、Preferences、Skills、
Goals、Projects は新しいschema fieldではなく、通常の単数形 `tag:` 規約
（`profile`、`preference`、`skill`、`goal`、`project`）です。1行に1つの
最小単位の事実を入力し、保存前に正確なNote recordをpreviewします。

保存は既存の `POST /api/items` を使って意図的に逐次実行します。途中で失敗
した場合は、保存済み・失敗・未保存の件数を表示し、未保存の全factを編集可能な
まま保持します。batch atomicityは保証しません。read-only serverでは現在値と
previewを利用できますが、保存は無効です。overviewはCLI/MCPと同じContext
Capsuleおよびhealth/currentness resolverを使い、既定はcurrent-onlyです。
「表示」で「現在＋要確認」または「要確認のみ」を選べます。「要確認のみ」は
定期再確認が必要な記録（stale）を表示し、再確認や方針変更の後も絞り込みを維持します。
件数欄には現在と要確認それぞれの全体件数が表示されます。レビューしても正しいと判断したstale factには**まだ正しい**を使えます。
1件ずつ明示的に再確認し、成功後に件数と表示を更新します。後で確認するものはstaleのまま
残し、内容が誤っていた場合は **Correct the record** を使います。CLIのcorrection proposal経路も別途利用できます。
昇格させません。superseded、expired、future-effective、conflicting、
historical-onlyは引き続き除外されます。

## 完了時に日付・日時を記録する

タスクの詳細を開き、**完了日時…** を選びます。

- **Now / 現在時刻**：タスクを完了にし、現在日時を秒精度で `done` に保存します。
- **Custom / 指定して完了**：日付を選んで完了します。**時刻（任意）** を空欄にすると `done:YYYY-MM-DD`、時刻を入力すると明示的な UTC 日時として保存します。例えば Asia/Tokyo の 2026-09-19 00:15 は `done:2026-09-18T15:15:00Z` になります。
- **キャンセル**・Escape・保存前に詳細を閉じる操作では、完了状態も `done` も変更しません。

時刻入力には画面に表示されるブラウザーのタイムゾーンを使います。
日時は UTC で保存し、日付のみの場合は選んだ日付をそのまま保存します。
Custom の時刻入力は分単位です。夏時間への切り替えで存在しない時刻は
保存せず、時刻が重複する場合はブラウザーの仕様に従い先の時刻を選びます。
Now は端末の時計を使います。既存の `done` がある場合は値と上書きの説明を表示し、
Now または Custom の保存を明示的に選んだ場合だけ置き換えます。
取り消し（Undo）では、元の状態と詳細情報を復元します。

従来の **完了** ボタンも使用でき、既存の `done` を維持します
（未設定なら日付を追加しません）。
**Complete + repeat**・一括完了・CLI/TUI の操作は従来どおりです。
「完了日時…」は選択したタスクだけを完了し、繰り返しの次回項目は生成しません。
状態と日付は既存のリビジョン検証付き更新で同時保存し、ID がある場合は
Native History の `completed` イベントも同じ更新に含めます。


**機能一覧 → 記録と整理 → Personal Context**の確認結果は、1件ずつ明示的に書き込む操作です。**Still correct** はstaleな事実を再確認します。**Correct the record** は元の記録を履歴に残し、`corrects:<旧ID>` を付けた訂正記録を新規作成します。Webではユーザーの明示操作により、正確なIDとsource revisionによるCASを伴う直接の確定書き込みです。CLIのcorrection proposal経路とは別です。**Changed over time** は以前正しかった記録を `replaced_by:` で後継に関連付け、必要なら後継に `valid_from:` を指定します。**No longer valid** は `valid_to:` で適用期間を終了します。**Review later** は操作をせず書き込みもありません。読み取り専用Webはこれらの書き込み操作を隠し、API側も書き込みを `403` で拒否します。

Personal Context の再確認方針: 各記録に適用中の再確認間隔、または定期再確認不要を
表示します。書き込み可能な場合、「定期的な再確認をしない」で `review:never` を
設定し、「既定の再確認方針を使用」で解除できます。これは再確認方針だけの変更です。
「まだ正しい」は別途 `updated:` を更新し、訂正・置換・失効の操作も引き続き可能です。
タグ別の方針は `personal_context.review.tag_policies` で設定します。
**優先度マトリクス** view は進行中タスクを Q1〜Q4 と未分類に分けます。重要度は人が
判断し、緊急度は読み込み時点の期限から算出します。グループを選ぶと対象タスクを確認
できます。手動 `priority` は別の情報として表示され、分類には影響しません。読み取り
専用で、元ファイルの順序を維持します。

`GET /api/priority-matrix` は `evaluated_at`、`timezone`、5グループすべての件数と、
quadrant ごとのタスク一覧を返します。

## 通常のメモ

[CLI・Web・Planner・TUI・MCPで共通の通常メモを利用する](ordinary-notes.md)。


### Planner DayのPast / Today / Future

Planner Dayは、/api/configが返すworkspace基準のTodayと、URLで選択した日付を使って、Past・Today・Futureを明示します。Todayでは従来どおり実行操作を表示します。Pastは記録されたcontextを読む画面、Futureは計画を確認する画面として扱います。TaskとHabitの通常の完了操作はTodayでだけ利用でき、PastやFutureの日付を完了日として誤って記録しません。Pastの予定は予定されたcontextであり、実際に起きた証拠とは扱いません。Plannerは過去のTask状態を再構成しません。
### Planner Pastのレビュー / アクティビティ

PastのPlanner Dayは、読み取り専用の`temporal-life-review-v1`契約を
`/api/temporal-review?date=YYYY-MM-DD`から取得します。選択日はworkspaceの
タイムゾーンで解決され、同じ有界モデルをCLIとMCP（`get_temporal_review`）でも
利用できます。表示する行は履歴上のライフサイクル証拠に限られ、予定や現在の
アイテム状態を過去の実績とはみなしません。不完全・切り詰められた履歴も明示します。
### Plannerの表示カスタマイズ

PlannerのDayでは、セクションの表示・順序と、標準／コンパクトの表示密度を
表示上の設定として変更できます。workspaceの既定値は`/api/config`で公開され、
バージョン付きのブラウザー内設定を優先できます。設定を既定値へ戻すこともできます。
これらはレコードの絞り込み、時間状態、変更操作、履歴の意味を変更しません。
Dayの構成を共有するには、**カスタマイズ → 適用済みの画面構成をURLに反映**を押して、
アドレスバーのURLをコピーします。有効な `layout` は、ブラウザーに保存された
セクションの順序・表示・密度より優先されます。リンクで開いた構成の変更はURLに反映し、
自動判定の時間帯はブラウザー内で管理します。いつもの構成に戻るには `layout` のない
`/planner` を開きます。
Plannerのスコープは`area`または`saved_view`のURLパラメーターでブックマークできます。
同じ共有スコープをAgenda、Command Center、通常メモ、Pastレビューの集約前に適用し、
ブラウザー側で取得結果を後から絞り込みません。
PlannerのTodayはworkspaceのタイムゾーンで解決され、画面復帰時または日付境界を
またいだ低頻度の再同期で`/api/config`から更新されます。ブラウザーのローカル日付は
権威あるTodayとして使用しません。
メインWeb UIのヘッダーからPlannerとQuick Captureへ直接移動できます。PlannerとCaptureには、
従来どおりメインWeb UIへ戻る明示的なリンクを残しています。

## ブラウザ向け添付アップロードAPI

`GET /api/attachments/upload`は内部pathを含まない上限・書込可否を返します。
`max_upload_bytes`は10 MiBと既存`attachments.max_file_bytes`（既存`max_bytes`
fallbackを含む）の小さい方です。新設定・依存は追加しません。body受信の総時間は30秒、
受信とcommitを含む同一app instanceの同時uploadは2件までです。

`POST /api/attachments/upload`は書込先sourceの既存項目へ1ファイルを添付します。
bodyはraw bytesです。JSON/Base64/multipartではありません。

| Header | 値 |
| --- | --- |
| `Content-Type` | `application/octet-stream` |
| `X-Lifetxt-Upload` | `1` |
| `X-Lifetxt-Item-Id` | 一意なcompact項目ID |
| `X-Lifetxt-Filename` | UTF-8 percent-encoded basename。JSでは`encodeURIComponent(file.name)` |
| `X-Lifetxt-Expected-Revision` | revision APIの正確なsource SHA-256、64桁小文字hex |
| `Authorization` | 既存API token設定時の`Bearer TOKEN` |

`BASE_URL`・`TOKEN`・取得直後の`SOURCE_REVISION`を使う例:

```sh
curl "$BASE_URL/api/attachments/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/octet-stream" \
  -H "X-Lifetxt-Upload: 1" \
  -H "X-Lifetxt-Item-Id: t1" \
  -H "X-Lifetxt-Filename: report.pdf" \
  -H "X-Lifetxt-Expected-Revision: $SOURCE_REVISION" \
  --data-binary @report.pdf
```

保存先は添付rootの`web-uploads`namespaceにserverがrandom生成しcreate-onlyで保存します。
filenameは表示metadataです。path・query・置換・symlink/executable override・圧縮body・
契約header重複は受理しません。traversal・絶対/Windows path・予約名・control/bidi文字・
symlink directory・非regular collision・実行拡張子・一般的な実行binary signatureを
拒否します。MIME allow/denyはfilename由来と実内容の保守的な分類の両方へ適用します。
PDF/PNG/JPEG/GIF/ZIP signature、UTF-8 text以外は`application/octet-stream`です。
malware scanや文書全体の検証ではありません。返却filenameはDOMへtextとして描画します。

要求markerはbrowser preflightを必要とします。`Origin`がある場合は、直接の要求または
明示的に信頼したproxyの実効scheme/host/portと一致する必要があります。CORSは追加しません。
`serve`/`web`はUvicornの暗黙のforwarding信頼を無効化します。TLS終端には
`remote.trusted_proxies`を設定してください。書き込み可能なnon-loopback bindはHTTPSまたは
認証付き暗号化トンネルが必要なことを警告します。Bearer tokenは平文HTTPを保護しません。
設定・脅威モデル・upgrade・機密capability/署名付きURLの扱いは
[配置・通信方針](web-transport-security.md)を参照してください。

成功は201、`attachment-upload-receipt-v1.schema.json`のversion、random
`attachment_id`、`display_name`、byte数、MIME、完全なsource/attachment revisionを
返します。内部file値、filesystem/journal/temp path、open commandは含みません。
`attachment_id`はreceiptの識別子で、認証情報・download URLではありません。将来の
projection/resolutionは#1100/#1101です。local項目は既存の補償・復旧付きjournal
transactionを通して通常の相対path付き`file:`を保存します。保存用16桁hashと完全な
返却revisionは別です。upload用spoolは使用せずlocal journalの復旧evidenceは保持します。
at-rest暗号化は#1098の別課題です。

不正入力400、認証/readonly/origin401/403、項目なし404、stale/衝突/storage409、
超過413、content/MIME/encoding415、未完/timeout408、revisionなし428、混雑429、
transaction/storage失敗503です。errorは内部pathを含まないbounded code/messageです。
409を新revisionで黙って再送しません。commit後のresponse喪失は成功の場合もあるため、
正規stateを再取得して明示的に再試行します。503ではlocal operatorがtransaction recoveryを
調査してから再送してください。

以下のWeb UIの添付操作（#1096）はこのAPIを使用します。
download・preview・provider・URL取得・archive
展開・同期は追加しません。既存generic item/edit/Markdown APIやlocal CLI/TUI/MCPの
表現は維持します。safe receiptだけでlegacy raw surface全体を外部向けに安全化したとは
扱いません（#1100）。

## Web UIからファイルを添付する

既存レコードの詳細画面を開き、**添付ファイル → 添付ファイルを選択 → 添付する**を操作します。IDを持つ書き込み可能なレコードが対象です。送信前にファイル名・バイト数・サーバーの容量制限を確認できます。空のファイル・既知の容量超過・安全でないファイル名はブラウザー側で拒否し、サーバー側でも容量・種類・権限を検証します。新規レコードや未保存の編集フォームには添付操作を追加しません。

成功するとレコードを再読み込みし、表示名・種類・容量を表示します。最新の添付結果は現在のブラウザーセッション内だけに保持し、ダウンロードリンクや全添付の一覧としては扱いません。既存の添付参照は概要画面で一般的な案内に置き換えます。明示的な元レコードの表示・エディタ・既存APIでは管理者向けの表現を維持します。プレビュー・ダウンロード・クラウドサービスのUIは追加しません。

添付中は二重送信を防止します。revision競合時は自動再送しません。**レコードを再読み込み**し、内容を確認してからファイルを選び直してください。認証・読み取り専用・検証の失敗も画面に表示します。応答の消失やサーバー復旧エラーでは既に添付が完了している場合があるため、再試行前に再読み込みした添付参照を確認してください。処理が終わるまでページを開いたままにしてください。画面を閉じたり移動したりすると選択ファイルをUIから解放しますが、送信済みの要求は取り消せません。ファイル内容や添付結果のメタデータはブラウザーのストレージに保存しません。


機密dataの保存時には、最終添付・atomic-write directory・正確なjournal artifact・
保持する復旧コピー・backup先をまとめて保護してください。lifetxtはそれらを暗号化せず、
OS-private evidence profileは権限の境界です。脅威モデル・コピー一覧・鍵と復旧・platform
暗号化の運用手順は[保存時の機密性](at-rest-confidentiality.md)を参照してください。


## 添付chunkのOS方針

chunk読取りには[任意導入の安全なLinux helper](attachment-snapshot-helper.md)が必要です。
この機能はLinuxを公式対象とし、他OSは当面非公式です。必要条件を確認できない場合は
chunk取得を拒否します。既存response fieldsとoffset/limit clampを維持し、他の添付操作には
既存方針が適用されます。

## 読み取り専用 Daily Flow Lite API

明示的なリクエストで提案を計算します。バックグラウンド計算や自動保存はありません。

```text
GET /api/daily-flow?date=2031-02-03&day_start=09:00&day_end=17:00
```

3つのパラメーターは必須です。日付は有効な `YYYY-MM-DD`（9999-12-31を除く）、
時刻は `HH:MM`（00:00〜23:59）を指定します。終了は開始より後に指定し、
`day_end=00:00` は翌日の午前0時です。任意の `area` または `saved_view`
（どちらか一方、最大256文字）は候補タスクだけを絞り込みます。
空き時間の検証に使う固定予定は絞り込みません。タイムゾーンは最初の有効ファイルの
ディレクティブとワークスペース設定に従い、未解決の local/host は拒否します。
タイムゾーン・順位・休憩の上書きパラメーターはありません。

JSONは共有コアの `daily-flow-lite-v1` / `lite-greedy-v1` モデルです。
`timeline` は固定予定と未保存の候補を区別し、`instants`、`free`、`unplaced`、
構造化された `why`、`diagnostics`、`completeness`、`evaluated_at`、`timezone`、
`scope`、`source_revision`、`window`、`policy` を返します。
不透明なソース識別子と読み取った実バイトのSHA-256リビジョンで古い結果を検出できます。
利用前に再取得してください。リビジョンは書き込み権限ではありません。
`Cache-Control: no-store` を付けます。

ローカルWeb APIの既存 `api.token` Bearer認証と、登録済みサーバーファイル全体を
読む権限を継承します。対象レコードのタイトルも返します。Remoteの利用者別可視性を
適用するAPIではなく、RemoteトークンやCookieはローカルAPIへの権限を与えません。
レコード単位の分離が必要な利用者にローカルの全体読み取りAPIを公開しないでください。
restricted-resource のRemote資格情報は既存の旧APIガードで拒否します。
クエリで追加ファイルを選択できません。ワークスペースのarchiveロールは除外し、
サーバー未登録のソースは追加しません。他の登録済み有効ファイルは予定・依存の文脈に使います。

必須値の欠落・クエリ長超過は422、日付・時間帯・タイムゾーン・候補スコープの不正は
情報を伏せた400、Bearer認証失敗は401です。計算結果は部分的・計算不能でも200なので、
HTTPステータスに加えて `completeness` を確認してください。
`occupancy_unavailable` では途中まで読んだレコード、ファイル名、非公開の件数、
空き時間を返しません。未対応の繰り返し・期間不明・DSTの診断は共有コアに従い、
占有が不明なら空き時間を保証しません。完全な入力での `insufficient_capacity`
（時間不足）と、占有情報の不完全さを区別します。欠落・破損・過大ファイルは安全側に停止します。

上限はファイルごと16 MB、合計400万文字と共有コアの制限（文脈10,000件、依存辺20,000本、
候補タスク・イベント各1,000件、スロット2,048件）です。占有情報を黙って切り捨てません。
読み取り後の変更を検出した場合は全体を1回再取得し、再度変更された場合は
`source_changed` として配置を返しません。応答後の編集までは防げません。
レコード・履歴・undo・提案を書き込みません。既存の起動時リビジョン統計初期化は維持します。
Planner Dayの任意表示は以下を参照してください。


## Planner Dayの「今日のおすすめ / Daily Flow」

`/planner`で**日**表示と今日・未来の日付を選び、**今日のおすすめ / Daily Flow**を
開いて開始・終了時刻（例：09:00と17:00）を入力し、**おすすめを取得**を押します。
終了の00:00は翌日午前0時です。読み取り専用でも利用でき、明示的な取得操作時にのみ
既存のDaily Flow APIをGETで呼び出します。`area` / `saved_view`は候補タスクを
絞り込みますが、固定予定の占有情報はworkspace全体を参照します。今日の判定と
応答のタイムゾーンはworkspace基準です。ブラウザーのタイムゾーンやURLの
タイムゾーン値でエンジンを上書きせず、その他のURL状態も維持します。

時系列リストはエンジンの順序を維持し、固定予定・未保存の提案タスク・提案休憩・
提案余裕時間を区別します。候補には見積もり全体、期限の判定、理由を表示します。
現在のAPIの休憩・余裕時間の既定値は0のため、共通モデルがそれらを返す場合のみ
表示します。UIにポリシー上書き機能は追加しません。**未保存・未実行**は提案を
示します。編集可能な通常タスクでは、**実行予定を確認**を押し、現在の開始日時と
提案された開始・終了日時を比較して、**実行予定を保存**を押します。提案された開始を
`do:` に保存します。終了は既存の見積もりから求めます。見積もり・期限・状態・完了日時
は保持します。元データが更新された場合は提案を再取得し、新しい時間帯を確認してください。
繰り返し・生成タスク・実行予定が複数あるタスクは対象外です。過去の日付の実績は
レビュー / アクティビティで確認できます。

完全・一部のみ・取得不可と占有情報の確認状態を明示します。**未配置タスク**、
**診断**、時点の通知・予定、完全性の理由、**参照元・リビジョンと取得条件**を
開くと応答の根拠を確認できます。繰り返し予定、夏時間、入力エラー、見積もり未記入
などは省略しません。表示する候補がないことや容量不足を配置成功とは扱いません。
参照元はパスではなくトークンとリビジョンで確認できます。**現在の記録の詳細を開く**
は完全なIDで既存記録を読み、通常のPlanner詳細ダイアログを開きます。IDのない
記録は参照情報のみを表示し、推測したリンクは作りません。

日付・スコープ・表示・workspaceの今日・対象時刻を変更すると結果を消去し、
処理中の古い応答も破棄します。表示を閉じても結果を破棄します。記録編集後や
提案を利用する前には再取得してください。スナップショット取得後の変更は自動検知
しません。読み込み・空の結果・時間指定エラー・アクセス拒否・接続やサーバーの
エラーを明示し、同じボタンで再取得できます。ファイルやブラウザー保存領域に
提案は保存しません。標準の開閉要素、ラベル付き入力・ボタン、状態通知とリストを
使い、キーボード・タッチ・スクリーンリーダーに対応します。safe area・ダークモード・
動きを減らす設定は既存の表示方針を使用します。Chromium自動テストは
320/360/390/430幅と短い高さを対象とし、iOS実機・VoiceOverの確認は人による
確認が必要です。

### Planner Todayの時間帯による強調表示

**日 → 今日**の**今の注目**は、既定で**自動**です。workspace時刻を使い、
朝（05:00–11:00）／日中（11:00–18:00）／夜（18:00–翌05:00）を切り替えます。
朝・日中・夜・標準を選ぶと、このページを開いている間だけ手動指定できます。
再読み込みで自動に戻ります。過去・未来・週・月の意味は変わりません。

朝は予定・タスク・今日のおすすめへの導線、日中は次の固定予定と、明示的に取得した
Daily Flowの現在以降の候補カードを強調します。夜は記録された完了・習慣・日誌への
導線を表示します。完了は既存のスコープ付きTemporal Reviewの記録に基づき、
提案や現在のタスク状態から過去の実績を作りません。レビューが不完全な場合や
読み込みエラーも表示します。この表示では提案の保存・完了・再配置を行いません。
理由・未配置タスク・診断は引き続き参照でき、提案は自動取得しません。

**カスタマイズ → 自動判定の時間帯**で、開始時刻をHH:MM形式かつ
朝 < 日中 < 夜の順に設定します。夜は翌朝まで続きます。既定値は05:00／11:00／18:00です。
既存のブラウザー内設定`lifetxt_planner_prefs_v1`の`time_bands`
（`morning`・`daytime`・`evening`）にだけ保存します。リセットで既定値に戻り、
古い設定や不正値は時間帯の既定値にフォールバックします。順序・非表示・密度設定は
保持します。ブラウザー保存が使えない場合はこのページ内だけ有効です。
旧クライアントは追加項目を無視し、旧クライアントで保存するとカスタム時刻が消える
場合があります。他端末との同期、サーバー設定キー、`config explain`項目、
life.txtの移行は追加しません。非表示セクションの導線も復活させません。
標準では強調を解除し、未完了の作業やクイックキャプチャへのアクセスを維持します。

`GET /api/config`には、UTCオフセット付きISO 8601形式のworkspace現在日時
`current_datetime`を追加しました。`today`と同じサーバー時計の取得結果を使います。
既存フィールド・認証は変えず、`Cache-Control: no-store`を維持します。
既存の1分間隔の同期と、画面復帰・フォーカス時の再確認を再利用します。
サーバー時刻からの経過は単調増加時計で計算し、端末のローカル時計は使いません。
時刻が欠落・不正・2分超の古さ・日付不一致、通信失敗、10秒超の応答遅延の場合、
自動表示は標準へ戻ります。画面復帰時は古い時刻を破棄して更新し、
新しいpolling用APIやDaily Flowの自動再取得は追加しません。

area／Saved ViewのTemporal Reviewは、既存の選択条件で対象を絞ったあと、
その対象に紐づくitem／progress／ticket／time-entryの履歴を保持します。
履歴自体にareaなどの選択用フィールドがなくても取得できます。Saved Viewの
並び順・件数制限は対象選択に適用し、レビューのイベント件数制限は関連履歴に
適用します。対象外の項目・履歴は含めません。不正な関連履歴の診断を保持し、
履歴欠落は不完全として表示します。現在の状態やdoneから過去の完了を作りません。
対象IDが一意でない場合や、選択対象を含む複数のparent値がある場合は、
内容を含まない汎用メッセージでHTTP 400を返します。レスポンス形式と
スコープ未指定時の挙動は維持します。

将来予定の取得には、既存のAgendaが定める終端未指定用の範囲を使います。
期限や日時を持つ項目もAgendaの並び順で返し、レビューの件数制限と
選択されたスコープ・projectで絞ります。繰り返しはAgendaの既存の366日先までの
展開を使い、繰り返しでない遠い将来の日付も対象になります。レビュー期間の
終端をまたぐ進行中の予定も含まれる場合があります。#1156を修正し、
レスポンス項目の変更やlife.txtへの書き込みは行いません。

## Task詳細画面の作業セッション

編集可能で `id:` を持つTaskを開き、**作業セッション → 作業開始**を押します。
既存の一括transactionによりTaskを進行中にし、timerを開始し、busyのpresenceを
開きます。**作業停止**は経過時間を記録し、presenceを閉じ、timerを停止します。
**完了して停止**はTaskの完了も同時に行います。他のTask/sourceのセッションは
停止できません。そのTaskを開いて操作してください。既存の `/timer` slash command
は別APIのままです。

画面のrecordに対応するfile revisionと独立したtimer revisionを整合readで固定します。
Taskの**Edit**も固定file snapshotを再利用します。保存中は二重送信を防ぎ、read-only、
生成record、IDなしでは更新できません。競合・拒否・結果不明時は操作を止めます。
**レコードを再読み込み**で最新状態を確認し、改めて操作してください。自動再試行や
background replayはありません。編集失敗時の入力は保持するので、控えてから編集を
キャンセルして再読込します。transaction結果が不明なら再試行前に管理者へ既存journal
の復旧確認を依頼してください。browser restartは操作を再送しません。observe/required
両modeとも通常UI更新はitem/timer/HTTP revisionを送信しlegacy fallbackを使いません。

## エラーからの復帰

エラーに **Try again（再試行）** が表示された場合は、その操作を1回再実行できます。
処理中は再試行ボタンが無効になります。**Technical details（技術的な詳細）** で
診断メッセージを展開し、**Close（閉じる）** でそのエラー通知だけを閉じられます。
他の通知や Undo 操作は保持され、再試行が失敗した場合はエラーが残ります。
結果不明の書込みを自動再送する機能ではありません。新規作成の結果が不明な場合は、
作成済みレコードを確認する案内に従ってください。

## Dashboard の読込みと部分的な取得失敗

Dashboard は正常な0件と取得失敗を区別します。取得に失敗した情報に依存する件数は
0ではなく **取得できません** と表示し、該当カードにも失敗を表示します。
Needs attention は取得できた側の行を残しつつ、一覧が不完全であることを示します。
完了数の取得失敗時は以前のグラフを隠し、グラフ描画の失敗は別の案内を表示します。

件数の上にある案内で、取得できなかった情報を確認できます。
**ダッシュボードを更新** を選ぶと、Dashboard の5つの読取リクエストを再実行します。
書込みの再送は行いません。更新中は読込み中と表示し、取得済み部分は利用できます。
以前の更新に対する応答が遅れて到着しても、新しい結果を上書きしません。


### 複数タスクの完了日時を指定する

**Items** でタスクを選択し、従来の完了ボタンの隣にある **完了日時…**
を選びます。選択・対象・除外の件数を確認し、**現在日時**・**日付のみ**・
**日付と時刻**を選んで **確認して完了** を押します。
現在日時は確認時点の同じUTC日時（秒精度）を全対象に使用し、再試行でも維持します。
日付のみは `YYYY-MM-DD` のまま保存します。時刻は表示されたブラウザーの
タイムゾーンで解釈してUTCで保存します。夏時間で存在しない時刻は拒否し、
重複する時刻は単体タスクの詳細画面と同じく先の時刻を選びます。
確認前の閉じる／キャンセル・Escape・背景クリックでは書き込みません。

対象は、書き込み可能で未完了のTタスクのうち、`done`・`repeat` がないものです。
生成レコード、読み取り専用、完了済み・中止済み、他種別は理由と件数を表示して除外します。
保存はタスクごとのため、途中で失敗しても成功分は完了のまま残ります。
結果は各タスクと件数で表示し、**失敗したタスクを再試行**では最新の内容を再検証して、
元の内容が変わっていないタスクだけを再試行します。変更されたタスクや、通信エラー後に
実際には完了していたタスクを上書き・重複送信しません。再読み込みして確認してください。

**成功したタスクを元に戻す**では元の状態と詳細情報を復元します。
完了後に変更されたタスクは上書きせず、復元失敗として残し、再試行できます。
ダイアログを閉じて再度開いても同じセッションの結果を保持します。
**現在の選択で新しく開始**を押すと以前の結果と取り消し操作を破棄して新しく開始します。
ページ再読み込み後には結果を保持しません。従来の完了・状態・プロジェクト・削除操作は
従来どおりで、繰り返しの次回タスクも生成しません。IDなしタスクは書き込み先の
ソース・行を一意に検証できる場合だけ対象とし、曖昧な場合は書き込みません。

### 関連を読む・辿る

項目の詳細から **関連** を開くと、明示された関係を一覧で確認できます。方向は現在の項目を基準とし、種類・相手のタイトル・取得できる状態と種別を表示します。参照先が欠落・曖昧な場合はその状態を表示し、別の項目を勝手に開きません。「前後・実現・置き換えのつながり」は既存の読み取り結果を使い、「日付が近い候補（導出）」は保存された関係と分けて表示します。取得上限や日付の整合性に関する警告も確認できます。取得失敗は該当なしと区別して表示します。

必要なときに **グラフを表示** を展開できます。一覧のタイトルはキーボードでも開けます。関連先を開くと、別のレコードを表示していることと移動元が表示され、**元のレコードに戻る** で元項目を再取得して関連タブへ戻ります。ブラウザの戻る・進むとID付きURLも利用できます。移動元はそのブラウザ履歴にだけ付く情報で、共有リンクを直接開いた場合は推測で表示しません。閲覧操作で関係を書き換えることはありません。

### 入力バーのスクロールと動きを減らす設定

表示設定で「動きを減らす」を有効にしてから、クイック追加または在席状態の
入力バーを開くと、スクロールアニメーションなしで入力欄へ移動します。
無効時は従来どおり滑らかにスクロールします。設定変更は次回の表示から
反映され、クイック追加の入力文字列選択も維持されます。

Items一覧の `j` / `k` による移動も「動きを減らす」設定に従います。
有効時は選択行へ即時に移動し、無効時は滑らかにスクロールします。

### 動きを減らす設定でKioskの自動スクロールを停止

`/?mode=kiosk&motion=reduce` を開くと、Kioskで自動スクロールを行いません。
表示中も有効な「動きを減らす」設定に従い、次のスクロール周期から停止します。
無効に戻すと次の設定周期から再開します。手動スクロールは引き続き利用できます。
URL指定は保存済み設定より優先されるため、保存済み設定を使う場合は
`motion=reduce` をURLから外してください。

Kioskの背景・カード・タイトル・補足文字は共通テーマの配色に従います。
`/?mode=kiosk&theme=dark` で暗色、`theme=light` で明色表示になります。
緑色のヘッダーはKioskモードの目印として維持されます。

Focus・Review・Graphの入力ラベルと一括完了日時ダイアログは、Kioskモードに依存せず共通フォームスタイルを適用します。各画面を開くか、タスクを選択して一括完了を実行する通常の操作で利用でき、追加設定は不要です。

Focus・Review・Graphでは、操作ボタンをラベル付き入力欄の下端に揃えます。「追加」「適用」を通常どおり利用でき、Reviewの小画面での縦並びも維持します。

統計画面の上部にある**開始・終了**で、タスク・習慣・ヒートマップ・気分・
経過時間の主グラフと種別・状態別内訳に同じ暦日範囲（両端を含む）を適用できます。
開始だけならページ読み込み時に取得したワークスペースの今日まで、終了だけなら
その29日前からを集計します。**最近30日**で両欄を空にし、この既定期間に戻します。
ワークスペースの今日を更新するにはページを再読み込みします。
Dashboardの全件内訳は変更しません。選択期間と取得結果の適用期間はそれぞれ表示され、
不正・逆転した期間では旧結果を消去して通信しません。

日・週（開始日から7日ずつ）・月（暦月）は期間内の集計単位で、途中の区間も終了日までです。
タスク・習慣・気分・経過時間に選択した単位を適用します。経過時間はプロジェクト別・期間別に表示し、
日付なしの時間は末尾の「日付なし」欄にまとめます。タスクのタイマー時間は一度だけ数え、
ポモドーロのfocus_session記録は含めます。ヒートマップのセルも指定範囲の暦日だけを表示します。

統計の内訳には、選択期間に明示的に保存された `record:focus_session` の件数、合計・平均・最長時間、
記録元別の件数と時間も表示します。タスクタイマーとポモドーロの記録は、ここではそれぞれ1セッションとして数えます。
正の `elapsed` がない記録は除外します。タスクの累積経過時間からセッションを推定することはありません。
日付なしのセッションも既存の内訳と同じく集計に含めます。

既存統計APIの集計基準は維持します。記録日は `done`、`on`、`due`、`do`、
`from`、`created`、`updated` の順に最初の有効値を使います。
タスクは記録日と現在の状態で集計し、日付なしは除外します。習慣は完了日を使い、
doneのない完了済み習慣は記録日を使います。連続日数は終了日時点で、それ以前も含み得ます。
気分は日誌の記録日、経過時間・内訳は日付なしの記録も含みます。
Web統計ではオフセット付き日時をワークスペースのタイムゾーンに換算してから日付を決めます。日付のみ、またはオフセットなしの日時は記載の日付を用います。
期間欄の下にある **日付と集計の関係** を開くと、日付をまたぐ日時の例と、
日付なしの記録がどの集計に入るかを確認できます。

Personal Contextの次の操作案内とServerのバックアップ案内リンクは、既読でもテーマに合う文字色と下線で表示します。各画面の案内リンクを通常どおり開けます。追加設定は不要です。

## Desk (`/desk`)

`/desk?lang=ja` または `/desk?lang=en` を開くと、Desk の表示言語を指定できます。URL で指定しない場合は `.lifetxt.json` の `web.language` が適用され、未設定時は英語になります。Desk からトップや Planner を開くと、表示言語が引き継がれます。

項目の詳細では、`url` に記載した HTTP・HTTPS のリンクを別タブで開けます。複数の `url` は個別に表示します。タスクを親子で並べるには、**設定 → 画面構成 → タスク → タスクの並べ方 → 親子でまとめる** を選びます。親に `id:project-a`、子に `parent:project-a` があると、両方が表示対象の日に子が親の下に並びます。期限区分をまたぐ子には元の区分を表示します。この設定は画面構成に保存できます。

カレンダーの **一日の表示** を **24時間時計** または **横タイムライン** にすると、グラフの **表示する記録** で予定・実績・両方を選べます。横タイムラインでは **表示時間帯** から終日・午前・午後・日中を選べます。日をまたぐ記録は、その時間帯と重なる部分を表示します。線や点を選ぶか、Tabで移動してEnterを押すと詳細を開きます。空白は、予定では時刻付き予定のない時間、実績では記録のない時間です。表示設定はレイアウトと一緒に保存・共有できます。時刻目盛と現在時刻の印で位置を確認でき、終日予定は一覧の先頭にまとめて表示します。

カレンダーの日・週・月と日グラフには、タスク（T）、予定（E）、リマインダー（R）、締切（D）の `at`・`on`・`from`（単独または `to` との組み合わせ）・`do`・`moved_to` を表示します。`due` は締切と表示します。例えば `[ ] T "資料を確認" at:2026-12-04T14:30` は14:30の予定に表示されます。`on:2026-12-04 at:14:30` でも指定できます。次の予定には当日の時刻付き予定が入り、締切、取消、完了したタスクは候補から外れます。空き時間は予定（E）の `at`・`on`・`from` 系だけで計算し、締切カードと締切カウントダウンは `due`、予定カウントダウンは時刻付きの予定（E）を使います。通知用のキーや `done` はカレンダーの予定に含めません。

**設定 → 画面構成 → 保存・共有** では、構成を版付きJSONで書き出せます。ファイルを選択すると列数と表示件数を確認でき、**読み込んだ構成を適用** で開きます。JSONに時計の個別設定や保存検索の条件は含まれません。共有URLが長すぎる場合にもJSONを使えます。名前付き構成はPCとスマホそれぞれの起動時に指定でき、URLで指定した構成やプリセットが優先されます。締切カードはコピーを選んで個別に表示方法と期間を設定できます。

**デザインJSONを書き出す** を選ぶと、現在の配置、名前付きレイアウト一式、テーマ、表示モード、PC／スマホ別の折りたたみと起動時構成、時計の外観を保存できます。画面構成エディターのプレビュー／一覧と縦横のガイド線も復元します。読み込むと各端末の構成名・列数・表示件数と、追加の保存レイアウト数を適用前に確認できます。異なる構成が同名の場合は、取り込む名前に番号を付けます。既存の配置JSONも引き続き使えます。保存検索の条件、時計の追加タイムゾーン、カウントダウンはデザインJSONに含まれません。

ファイルを使わずに持ち出すには、画面構成の「保存・共有」の先頭にある **デザインをコピー** でデザインJSONをクリップボードへ入れ、移行先で **貼り付け欄** に貼って **貼り付けた内容を確認** を選びます。確認と適用はファイル読み込みと同じ手順です。

予定・締切・集計・習慣のカードで **表示密度 → 小型グラフ** を選べます。自動では小さなカードの要約にグラフを使い、テキスト要約を選ぶと文字だけで表示します。カード名をタップするかEnterで通常表示を開けます。

タスク・アイテム検索・保存した検索のウィジェットでは **表示形式 → カード** を選ぶと、各項目を期限の状態で色分けしたカードで並べます。進捗バーとタグも表示し、幅に応じてカードの列数が変わります。既定はリストで、完了・開始・詳細の操作はリストと同じです。表示形式は保存レイアウト、共有URL、JSONの書き出しに含まれます。

**表示形式 → ボード** を選ぶと、同じ項目を「未着手」「進行中」「完了」の列に件数付きで分けて表示します。編集可能なタスクを別の列へドラッグすると状態が変わり、「完了」へ落とすと完了日時の入力画面が開きます。チェックボックスと開始・停止ボタンはキーボードやタッチでの代替操作として残り、読み取り専用ではドラッグできません。ウィジェットの幅に合わせて列を折り返すため、狭い画面でも縦に移動してすべての列を確認できます。

**画面構成 → ウィジェットを追加 → 優先度マトリクス** で追加できます。未着手・進行中のタスクを重要度（`importance`）と期限から4象限に分類します。重要度が未設定・無効、または期限が無効なタスクは **未分類** に表示します。分類を選ぶとタスク一覧が開き、タスクを選ぶとDeskで詳細を表示します。Deskの対象範囲を変更すると、マトリクスもその範囲に切り替わります。

気分は直近14日分を小型の折れ線で表示し、記録のない日をまたいで線をつなぎません。**集計 → プロジェクト進捗**では、小型グラフに出す対象を選べます。自動選択のときはタスク件数の最も多いプロジェクトを表示します。

ウィジェットを選び **個別設定** を開くと、表示名・アクセント色・左右の余白を変更できます。表示名はプレビューや移動用の一覧にも反映されます。投稿ウィジェットでは **投稿フォームの初期種類** も選べます。例えば、元をタスク用にし、コピーを日誌用として配置できます。設定はウィジェットごとに保存され、共有URLとレイアウトJSONにも含まれます。**個別設定を初期化** で、選んだウィジェットのこれらの設定を既定値に戻せます。

**設定 → 画面構成 → ウィジェットを追加**から **ローテーション** を追加します。**切替対象** で同じ画面構成に表示中のウィジェットを選びます。画面構成に表示していない種類も候補に含まれ、表示タイルを追加せずローテーション内に表示できます。**同じ種類を別枠で追加** すると、未配置の種類を複数登録できます。**切替順・対象ごとの設定** の上下ボタンで順番を変え、追加した別枠ごとに表示名や見た目を設定できます。配置済みの対象は、プレビューでそのウィジェットを選び **個別設定** を開きます。ローテーション内の対象名または **↗** を押すと通常のウィジェットを開けます。**切替間隔** は5〜300秒で、初期値は30秒です。枠内にポインタがある間や操作ボタンにフォーカスがある間は自動切替を一時停止します。タブが非表示のときや、動きを減らす設定が有効なときも自動切替は停止します。**前のウィジェットへ** と **次のウィジェットへ** で手動で切り替えられます。

ローテーション内のボタンやリンクは実際のウィジェット操作につながります。入力欄にフォーカスすると通常のウィジェットを開いて入力欄に移るため、クイック追加などのフォームも利用できます。非表示にしたウィジェットや削除したウィジェットは飛ばします。複製した枠ごとに切替対象と間隔を設定できます。設定と切替順は保存した画面構成、共有URL、デザインJSONに含まれます。

**アイテムの投稿**は、**設定 → 画面構成 → ウィジェットを追加**から配置できます。**新規アイテム**を押し、種類、状態、タイトルを入力します。種類に応じて期限・予定日時・宛先などの欄が表示されます。プロジェクト・タグ・複数行の本文も入力できます。予定は日付だけなら終日、開始時刻だけなら時刻指定、開始と終了を入れると同日内の時間帯になります。**投稿**を押すとワークスペースに保存されます。投稿結果を確認できないと表示された場合は、アイテム一覧に投稿が入っているか確認してください。

**タスク・記録のウィジェット**

**設定 → 画面構成 → ウィジェットを追加** から、必要な一覧を選んで配置できます。

- **タスク** — 進行中タスク、保留タスク、確認待ちタスク、依存関係で停止中、予定未設定タスク、期限未設定タスク、予定タスク（7日間）、今日完了したタスク。
- **そのほかの記録** — リマインダー（7日間）、最近のノート、リンク付きノート、最近の日誌。

7日間の一覧は、ワークスペースのカレンダーに従い今日から6日先までを表示します。「予定未設定」は予定日時、「期限未設定」は `due`、「今日完了」は `done` を確認します。「リンク付きノート」には HTTP・HTTPS の `url` があるノートが並びます。タイトルを選ぶと詳細が開きます。各一覧には現在のDeskの対象範囲が適用され、最大30行を表示します。30行を超える場合は見出しに表示数と全件数が出ます。

**自分用バックアップを書き出す**では、追加タイムゾーン・カウントダウン、保存検索条件・小型グラフの対象プロジェクトを個別に選べます。どちらも初期状態では選択されていません。インポート画面で置換対象を確認できます。バックアップにある保存検索枠だけが置き換わります。共有URLとデザインJSONにはこれらの個人設定を含めません。

**設定 → 画面構成 → ウィジェット追加**から、**期間の経過**と**予定・締切カウントダウン**を追加できます。期間には開始・終了日時を指定します。カウントダウンは指定日時、次の時刻付き予定（30日先まで）、次の未完了の締切から選べます。日付だけの締切はその日の終わりを対象にし、予定と締切は表示対象のスコープに従います。日時はワークスペースの時計基準です。カードをコピーして別々の対象を設定でき、**表示密度 → 小型グラフ**でミニ表示を選べます。指定日時を持ち運ぶには、自分用バックアップで時計の設定を含めます。

**設定 → 外観 → 表示モード** から **自動・PC・スマホ** を選べます。既定の自動は画面幅とタッチ入力に合わせます。PCは保存された列構成で表示し、スマホは画面が広くても一列で表示します。スマホ表示では画面下部の **ウィジェット** から、表示中の項目の一覧を開けます。**移動** で選んだウィジェットへジャンプし、折りたたんでいた場合は展開します。同じ画面で表示モードの切替と折りたたみができます。PC表示では **設定 → ウィジェット** から開けます。カード右上の **−** で折りたたみ、折りたたんだカードを選ぶと再展開できます。選択はこのブラウザーに保存され、折りたたみ状態はPCとスマホで個別に保存します。

自動ではスマホや縦向きの小型タブレットを一列で表示し、横向きのタブレットで操作領域が十分あれば複数列で表示します。高さの低い横向き画面では移動リンクをヘッダーと同じ行に置きます。補助操作は **その他** から開けます。縦向きでは画面下部の **カレンダー**・**タスク**・**クイック追加** から目的のウィジェットへ移動できます。一列表示ではDesk全体をスクロールして各ウィジェットの内容を読めます。指定した高さは最小高さになり、予定やタスクが増えると枠も伸びます。要約表示を選んだウィジェットは、タイトルをタップして全文や操作を開けます。**設定 → 画面構成** でタイルをタップすると設定欄へ移動し、プレビューに戻るボタンで同じタイルへ戻れます。

PC表示の組み込みプリセットでは、ウィジェットの自動高さを画面内に収まるよう調整します。固定サイズなどで枠が収まりきらない場合、通常の列配置では対象の列だけをスクロールできます。キーボードでは列にフォーカスして矢印キーで移動できます。自由配置と列をまたぐカードがある構成ではボードをスクロールします。クイック追加の高さが自動なら、狭い列でも入力フォームを直接使えます。

PCの積み重ね配置で、**設定 → 画面構成** のプレビューからカードを選び、**列の上下固定** を設定します。**上に固定** と **下に固定** のカードは列の端に並び、その間の通常カードは独立してスクロールできます。上下のカードだけで高さが足りなくなった場合は、列全体もスクロールできます。スマホ・自由配置・列をまたぐ配置では通常の並び順で表示します。

中央のカードで **自動高さの伸び方 → 空き領域まで伸ばす** を選ぶと、そのカードの固定高さを解除して空き領域を使います。複数のカードに設定すると、各カードの最小高さを確保したうえで余った高さを分けます。**高さ不足時に自動で折りたたむ** を有効にしたカードは、PCの高さ自動調整が有効なときに折りたたみの対象になります。列の末尾に近い中央カードから優先し、空きが戻ると再展開します。折りたたまれたカードはその場で手動でも開けます。上下固定と自動折りたたみの設定は保存・共有できます。 ウィジェット設定で **常に折りたたむ** を有効にすると、再読み込み後もPC・スマホの両方でタイトルだけを表示します。タイトルを選ぶとダイアログで一時的に開き、閉じると折りたたみ表示に戻ります。

スマホの縦画面では、予定やタスクをタップすると詳細が画面の下から開きます。項目が多いときは詳細の中をスクロールでき、下部の **閉じる** で一覧に戻れます。

対応ブラウザーでは、ソフトウェアキーボードで表示領域が狭まると、Deskの上下のナビゲーションを一時的に畳み、入力欄やダイアログを見える範囲に収めます。キーボードを閉じるとナビゲーションが戻ります。検索欄のキーボードには検索、コマンド欄には実行に対応するキーが表示されます。

検索の **絞り込み** とカレンダーの **日付の連動** は、必要なときに開けます。保存検索の冒頭には使っている条件を表示します。集中作業では残り時間、習慣では当日の完了状況をバーでも確認できます。ウィジェットは列の実際の幅に合わせて見出しと操作を折り返します。

カレンダーの **今日** には、今日と重なる終日予定や日をまたぐ予定も表示します。終了時刻がある予定は開始から終了まで **進行中** と表示し、終了後は薄く表示します。

ヘッダーの **更新** を押すと Desk のデータを読み込み直します。**設定 → 外観** の自動更新メニューで **オフ・15秒・30秒・1分（既定）・5分** を選べます。設定はブラウザーに保存され、タブを表示していない間は定期取得を停止します。状態の色はカスタム設定も含めて State と共通です。

常時表示にも使える作業画面です。ワークスペース時刻、今日のカレンダー、タスクを表示します。予定やタスクをクリック（Enter）すると詳細を確認できます。タスクの完了・開始/停止とクイック追加は既存のリビジョン保護付きAPIを使い、読み取り専用では無効です。カレンダーゾーンは今日/7日間/月グリッドを切り替えられます（月は日を選ぶとその日の予定を表示）。タスクの詳細では期限を変更でき、予定の詳細からはその日のPlannerを開け、開始・終了が1件ずつの時刻付き予定はタイトルと時刻を編集できます（日付を変えると開始・終了が同じ日数だけ移動します）。`at` が1件だけの予定もタイトル・日付・時刻を編集できます。 タスクの完了ボタンを押し、**今すぐ完了**を選ぶか、日時を入力して**指定した日時で完了**を選びます。Deskの時計と同じタイムゾーンの日時を `done:` に記録します。詳細から全項目編集（タイトル・状態・種別・`key:value` 詳細）ができ、クイック追加はクイックキャプチャと同じ記法（Quick/todo.txt）とプレビュー確認に対応します。**設定 → 外観** でテーマ（自動/ダーク/ライト）を切り替えます。通知は **設定 → 通知** から変更できます。**全画面**ボタンでブラウザの全画面表示を開始・終了します（Escでの終了にも追従し、非対応ブラウザではボタンを表示しません）。

**状態**ウィジェットには、自分の状態名・活動名・開始時刻・経過時間を表示します。**変更**を押し、標準の状態または**カスタム…**を選び、必要に応じて活動名を入力します。**設定**を押すか入力欄で Enter を押すと、クイックステータスと同じく以前の状態を閉じて新しい状態を記録します。**現在の状態を終了**を押すと、その状態を閉じます。同じ状態を選ぶと開始時刻と活動名を維持します。もう一度記録を開始したい場合は**同じ状態でも再開始する**を選んでください。保存に失敗した場合は入力が残ります。データが他で更新されたときは、フォームを閉じて開き直し、最新の状態を確認してから再度操作してください。

各ブロックは、そのデータが届いた順に表示します。届くまでは「読み込み中…」と表示し、「予定はありません」などの空の表示はデータを読めた後にだけ出します。最初の読み込みに失敗した場合は、読み込めなかったことを表示します。変更は結果が画面に反映されるまで処理中（「保存して最新の内容を読み込み中…」）となり、その間に次の操作をすると待つように案内します。データが別の場所で更新されていた場合は保存せず、最新の内容を読み込み直すので、確認して操作し直してください。書き込みを自動で再試行することはありません。読み込み直しに失敗した場合は、ページの再読み込みを案内します。

画面構成では、最初は非表示の情報ブロックも追加できます。**習慣**は未完了のHabitと今日の完了状況、**メッセージ・メモ**は自分宛て（宛先なしを含む）で未確認のメッセージと最近のメモ5件、**今後の締切**は今日から14日以内の締切と残り日数、**集計**は今日の完了数・期限超過数・未完了タスク数とプロジェクト別の内訳を表示します。これらは表示している間だけ読み込み、項目を押すと詳細を開きます。

書き込み可能なDeskでは、未完了のタスクをカレンダーの空き時間へドラッグすると予定日時（`do:`）を、締切タイムラインの日付見出しへドラッグすると期限（`due:`）を設定できます。どちらもリビジョン確認付きで保存し、取り消せます。

カード表示とボード表示では、編集できるタスクに日付選択付きの **期限** チップが表示され、`due:` を直接変更できます。タスクを右クリック、タッチで長押し、またはタスク行にフォーカスしてShift＋F10（またはメニューキー）を押すと、**完了**・**明日へ**・**開く** のメニューを開けます。ドラッグは不要です。これらもリビジョン確認付きで保存し、取り消せます。既定のリスト表示は変わりません。

**要注意** と **ピン留めと最近開いた項目** のウィジェットでも、ウィジェット設定で **カード** 表示を選べます。要注意のカードは理由（期限切れ・未読メッセージ・未整理）ごとに色帯と件数バッジで表示し、ピン留めと最近開いた項目は種類ラベル付きのタイルで表示します。

カレンダーの一日の表示を図（24時間時計またはタイムライン）にしている場合、週表示は時間グリッドになります。日ごとの列に時刻付きの予定を開始・終了時刻の位置に表示し、重なる予定は横に並べます。終日予定は列の上部に表示し、今日を強調します。一日の表示が一覧のときは、週表示も一覧のままです。

**今後の締切**を追加し、画面構成のプレビューで選択します。**締切の表示 → タイムライン**に切り替え、**表示期間**で7・14・30・90日から選びます。今日から指定日数先までの締切を日付順にまとめ、件数の多い日ほど長いバーで示します。期限超過は末尾にまとめ、項目から詳細を開けます。カレンダーとの連動で今日以外を選ぶと、その日の締切だけを表示します。元の表示に戻すには **一覧** を選びます。タイムラインの設定は画面構成と一緒に保存・共有できます。

**設定 → 時計**、または画面構成の時計カードから時計の表示を変えられます。デジタル・特大デジタル・アナログ、大きさ、12/24時間、秒、日付の形式（上部バーの時計と同じ記号を使う自由書式を含む）、曜日・週番号・通日、他のタイムゾーン（6件まで）、今日・今週（月曜始まり）・今月・今四半期・今年の経過バー、指定した日時までのカウントダウン（名前付きで最大6件、秒表示を選択可）、今日の次の予定までの時間を選べます。時刻はすべてワークスペースの時計が基準です。設定はこのブラウザにだけ保存され、使えない保存値は既定値に戻ります。

**見た目**では、時刻と日付を横並び・上下に配置し、揃え、余白、書体、文字の太さ、時計の色を個別に指定できます。プレビューで確認でき、設定は名前付きレイアウトと設計 JSON に保存されます。

**時刻の表示**で**標準**を選ぶと、時の先頭ゼロ、12時間表示での午前・午後の位置、秒の大きさを指定できます。スマホのウィジェットでは小さい秒表示が省略されます。**自由書式**を選ぶと、`HH:mm:ss` や `A h:mm` などでデジタル時計の表示を直接指定できます。アナログでは時・分の目盛りの種類や、文字盤に表示する数字を選べます。設定を変更したときや自由書式の入力欄から移動したときに、プレビューに反映されます。初期値に戻すには **時計を標準に戻す** を選びます。

**画面構成**から作業用のブロックを追加できます。**アイテム検索**はキーワード・種類・状態・タグ・プロジェクトを組み合わせて検索し、最大50件を表示します。結果をクリックするかEnterを押すと詳細を開き、編集できるアイテムはそこで更新できます。**要対応**には期限超過タスク、未確認メッセージ、プロジェクト・期限・担当者のない未完了タスクや締切を表示します。表示条件を選べるほか、項目の詳細で期限を変更したり、行のボタンから完了・確認済みを記録したりできます。枠内の更新に失敗しても直前の結果が残ります。**メモ帳**は下書き1件をこのブラウザーに保存します。タイトルを入力して **ノートとして保存** を押すと、ワークスペースに通常ノートを追加します。保存が失敗した場合は下書きが残ります。

検索結果を常に表示するには、**アイテム検索**に条件を入力し、**ウィジェットとして保存**を選びます。名前を付けて最大3件まで保存でき、それぞれ個別に更新できます。名前や条件の変更・削除は各ウィジェットの **編集** から、表示・配置・大きさの変更は **画面構成** から行えます。名前と検索条件はこのブラウザー内に保存します。共有URLには配置だけが入り、共有先で検索を保存済みの場合は、そのブラウザーの検索が表示されます。

**画面構成**では、**列数**（1〜4）、各ブロックの表示・順序・配置先、文字サイズを調整できます。2列構成では、左列の幅を25〜75%の範囲でスライダーまたは数値入力で指定できます。3・4列構成では、**列の幅** の各欄に割合を入力します。各列は15%以上で、合計が100%になるよう他の列の割合も調整します。組み込みの **今日の仕事** では検索・要対応・メモ帳を、**一覧表示** では予定・タスク・締切・集計などをまとめて開けます。普段の構成はブラウザーに保存されます。構成に名前を入力して **レイアウトを保存** を選ぶと、時計の設定も含めて **保存済みレイアウト** から呼び出せます。**標準に戻す**で標準の画面に戻ります。

**画面構成 → 保存・共有 → デザインの一括管理**では、保存済みレイアウトを選択して一つの JSON に書き出せます。別のブラウザではデザイン集を選び、必要な項目をチェックして保存します。同名時は別名・上書き・スキップを選べます。取り込み後は **保存済みレイアウト** から切り替えます。最大20件まで保存でき、個人用タイムゾーンとカウントダウンはデザイン集に含まれません。名前付きレイアウトにはテーマと表示モードも保存されます。

**各ウィジェット → 個別設定**では、背景（フラット・浮き上がり・枠線）と角丸を選べます。標準に戻すには自動を選びます。

**画面構成 → 保存・共有 → 画面構成をURLに反映**を押し、アドレスバーのURLをコピーすると、ブロックの表示・順序・サイズ・文字サイズ・表示密度を共有できます。有効な `layout` は `preset` とブラウザーの保存構成より優先します。無効または未対応の値なら、プリセットまたは保存構成に戻ります。`/desk?preset=standard|clock|tasks|calendar|workday|overview|triage|notes|focus|daily|life-dashboard|balance|analytics|ambient` でプリセットを開けます。リンクから開いた構成の変更はURLに反映されます。いつもの構成に戻るには両パラメーターのない `/desk` を開きます。テーマと時計の個別設定はブラウザー内で管理します。画面幅が足りないときは列を折り返し、同じ段にある列の比率を保ちます。狭い画面では縦一列に並べます。複数列にまたがるウィジェットは、またがる列の下に配置します。

**設定 → 画面構成** の **表示プレビュー** が編集画面です。実画面の位置・幅・高さを同じ縮尺で表示します。 プレビュー上部の **縦線** と **横線** でグリッドを個別に切り替えられます。グリッドの選択はこのブラウザーに保存されます。列数・列幅・全体の文字サイズは **列・文字サイズ** にあります。タイルのつまみをドラッグして別のタイルの前後や任意の列の末尾に移動できます。右下のハンドルをドラッグすると高さと使用列数を変更できます。タッチ操作では、つまみをタップしただけの場合や、ハンドルを元の位置に戻して指を離した場合は配置や大きさを保存しません。矢印キーで選択を切り替え、Shift＋矢印キーでサイズを変更できます。タイルを選ぶと、右側（狭い画面では下）の **ウィジェット設定** に、高さ・表示密度・使用列数・文字サイズなどを表示します。**小・中・大・特大** は高さと幅をまとめて設定し、**小** は表示もコンパクトにします。時刻や主要な項目だけを表示するには、**表示密度 → 小さな枠向けの要約** を選びます。タイルのタイトルから通常表示を開けます。ごく小さいタイルだけ適した要約に自動で切り替えます。枠の大きさにかかわらず操作欄を使いたい場合は **常に操作欄を表示** を選びます。数値で高さを指定するには **高さ固定** を選びます。複数列表示では、画面が低い間は収まる高さに縮め、画面が広がると指定値まで戻ります。**下まで広げる** を選ぶと空きに合わせて伸び、カレンダーとタスクでは **自動** も同じ動作になります。各列の **ウィジェットを追加** や **同じウィジェットを追加** で配置できます。データ表示のコピーは元の内容を表示し、**ウィジェットを操作** から元の操作を開けます。

大きさは直接変更できます。2列構成では列の間の境界をドラッグすると左右の幅（25〜75%）が、ブロックの下の境界をドラッグするとそのブロックの高さが変わります（タッチ操作にも対応します）。境界はキーボードでもフォーカスでき、矢印キーで調整し、ダブルクリックまたはEnterで自動に戻ります。画面構成ではブロックごとの文字サイズ（全体と同じ/小/中/大/特大）を選べます。**大きさを戻す**は幅と高さを自動に戻し、列の幅の選択もドラッグで指定した幅を解除します。大きさもそのブラウザに保存します。狭い画面では境界のドラッグは使えませんが、指定した高さは反映します。

**設定 → 画面構成 → ウィジェットを追加** から **受信箱** と **振り返り** を追加できます。受信箱は統合インボックスの未処理・保留件数、未処理項目と未確認メッセージを表示します。振り返りはワークスペース全体の今週・今月の完了・未完了タスク数、日誌数、最近完了したタスクを表示します。**統計** はワークスペース全体の件数と種類別・状態別の内訳を表示します。各ウィジェットから詳細画面を開けます。**配置方式 → 自由配置** では、プレビューの空き領域にドラッグするか、横位置・上からの位置・幅を指定できます。重なるタイルは下へ移動します。自由配置は使える横幅に合わせて伸縮します。各ウィジェットの最低高を確保し、収まらない場合は縦スクロールします。狭い画面では列に沿って縦に並びます。

プリセットの切り替えや標準へのリセットの直後は、上部の **配置を元に戻す** で直前の配置に戻せます。保存と共有は画面構成の上部から利用できます。スマートフォンではカードをタップすると設定欄へ移動し、上部の補助操作は **その他** から開けます。

### 生活の可視化

- **カレンダー** のカードを画面構成で選び、**一日の表示** を **24時間時計** または **タイムライン** にします。選択日の予定と自分の活動記録をそれぞれ表示します。終日予定は一覧に表示し、終了時刻のない活動は開始点を示します。項目を選ぶと詳細を開けます。週・月の表示はカレンダーの従来モードです。
- **集計** のカードで **集計の表示** を切り替えます。**日次進捗** は今日が期限のタスクと今日の習慣を別々に集計し、リング・バー・数値を選べます。習慣は通常完了と最小版を完了数に含め、休息日は対象件数から外します。**プロジェクト進捗** はプロジェクトごとのタスク件数に占める完了件数を表示し、カードを開くと対象タスクを確認できます。
- **習慣** のカードで **習慣の表示期間** を4・12・26・52週から選びます。履歴を見る習慣を選ぶと、通常完了、最小版、休息、未記録の日が表示されます。日付を選ぶと習慣の詳細が開きます。矢印キーでも日付を移動できます。
- **気分の推移** はワークスペース全体の日誌の気分記録を統計と同じ1〜4の尺度で日別に表示します。**気分の表示期間** で期間を指定でき、未記録の日はグラフが途切れます。日付のリンクからその日の Planner を開けます。
- **設定 → 時計 → 経過バー** で **今月** と **今四半期** を選べます。**画面構成** の新しいプリセットは **日常・生活ダッシュボード・生活バランス・活動分析・常時表示** です。

### 集中作業・アイテム操作

- **設定 → 画面構成 → ウィジェットを追加** で **集中作業** を選びます。ポモドーロの開始ボタンに集中・短い休憩・長い休憩の時間が表示されます。計測を始めると、ボタンが **一時停止**、**再開**、**停止** に切り替わります。集中が終わると **短い休憩を開始**、休憩が終わると **集中を開始** が主ボタンになります。次の計測はボタンを押すと始まります。計測状態は同じブラウザーでの再読み込み後も引き継ぎます。ウィジェットの **時間設定** から編集ダイアログを開きます。各時間を1〜180分（既定は25分・5分・15分）で入力し、**保存** を押すと次回の計測から反映されます。
- 集中作業ウィジェットの **タスクを選ぶ** やタスクの詳細画面から対象を固定できます。IDが付いた編集可能なタスクでは、共有作業タイマーの記録と子タスクの追加・完了を利用できます。
- **設定 → 画面構成 → ウィジェットを追加** で **タイマー・ストップウォッチ** を選びます。タイマーは分と秒（1秒〜23時間59分59秒）を指定し、ストップウォッチは経過時間をミリ秒まで表示します。それぞれ独立に開始・一時停止・再開・リセットでき、同じブラウザーで再読み込みしても計測を引き継ぎます。 同じウィジェットを追加すれば複数のカウントダウンやストップウォッチを同時に使えます。タイマーごとに **終了音** を設定できます。再読み込み直後は、ブラウザーが音声を許可するまでページ上での操作が必要な場合があります。
- 詳細画面の **ピン留めする** を押すと、**ピン留めと最近開いた項目** ウィジェットから再度開けます。登録情報はブラウザーに保存します。IDのない項目を移動・改名したときは、元の位置の項目として表示できなくなる場合があります。
- **コマンド** または `Ctrl+K`（Macは `⌘K`）で、`/add`、`/state`、`/done`、`/due YYYY-MM-DD`、`/timer` を実行できます。対象のタスクはコマンド画面で確認できます。

### 日付連動・表示操作

- カレンダーで **選択日** を指定します。期限タスク・締切はそれぞれ連動を選べます。**空き時間から予定を追加** を開いて候補を選ぶと、開始・終了日時が入った状態で予定を作れます。
- **設定 → 画面構成** でカードを開き、右側に列があるウィジェットの使用列数を選べます。狭い画面では画面幅に合わせて折り返します。空き列では **ウィジェットを追加** から非表示の項目を選べます。ヘッダーから一時拡大と保存済みレイアウトの切り替えができます。
- データを取得するウィジェットは個別に更新できます。同じ表示条件での再取得に失敗すると、直前の内容と最終成功時刻を残してエラーを表示します。カレンダーの日付や表示範囲を切り替えると、選択中の範囲の読み込み状態を表示します。日付と連動したタスク・締切も選択日に合わせて更新します。
- **画面共有モード** は作業内容を一時的に隠し、時計を表示できる構成では時刻だけを残します。同じタブで再読み込みしても適用され、ボタンで解除できます。

### 習慣の記録・元に戻す

- **習慣**ブロックの行から **完了**、**最小版**（`habit_minimum` がある場合）、**休む** を記録できます。記録後は **完了を取消** または **休みを取消** で今日の記録を外せます。保存するキー（`done`、`habit_minimum_done`、`habit_rest`）は Planner と同じで、`habit_cue` と `habit_minimum` を行に表示します。読み取り専用では記録ボタンを表示しません。
- タスクの完了・開始/停止と習慣の記録の後は、約30秒間 **元に戻す** を表示します。保存直後のリビジョンのまま戻すため、その後に別の更新があった場合は戻さず、その旨を表示します。次の書き込みをすると前の操作は戻せなくなります。繰り返しタスクの完了は次の回を作るため対象外です。画面共有モードでは表示しません。

### 表示範囲

ヘッダーの表示範囲で、**すべて**・Area・保存ビューを選べます。カレンダー、次の予定、タスク、要対応、習慣、メッセージ・メモ、締切、集計に同じ範囲を適用します。保存ビューは設定した検索条件・並び順・件数上限で対象を決めます。検索、保存した検索、ピン留め、集中作業、Status は絞り込みません。**クイック追加の書き込み先は変わりません。** 選択はこのブラウザーに保存し、保存した範囲がなくなった場合は「すべて」に戻して知らせます。

Quick capture の入力欄にある拡大ボタンで、同じ下書きを広いダイアログで編集できます。**設定 → 画面構成 → クイック追加 → ウィジェットのカスタマイズ** の「表示するボタン」で、拡大・追加・新規追加・気分・日記・再開を個別に切り替えられます。

Quick capture の **ダイアログで新規追加** から、種別・タイトル・詳細を入力して投稿できます。クイック入力中の下書きは保持されます。

### 時間の通知

ヘッダーの **通知** で、予定の開始前、ポモドーロの集中・休憩の終了、メッセージのリマインダー（`notify_at` など）を選べます。最初はすべてオフです。事前通知は0〜1440分をカンマ区切りで最大8個指定できます。0は開始時で、各時刻に一度通知します。種類別に音・ブラウザー通知を選べます。ブラウザー通知には許可が必要です。おやすみ時間帯を有効にすると、日をまたぐ場合も音とブラウザー通知を抑え、画面内通知は残します。予定は表示範囲内の今日・明日の時刻付き予定とリマインダーが対象です。通知はDeskを開いている間だけ動き、非表示のタブでは遅れることがあります。通知APIがない環境ではメッセージのリマインダーを利用できないと表示します。画面共有モードでは通知の種類だけを表示します。



### Desk: 表示サイズと省電力（電子ペーパー）プロファイル

Desk は 240x240 から 4K まで対応します。ツールバーのボタンは単語の途中で折り返さず、操作部品は 24 px 以上を保ち、幅 2560 px 以上では拡大します（2560/3840 px で 150%/200%）。

電子ペーパー、モノクロ、低電力の画面では `/desk?profile=eink` を開きます。白黒の高コントラスト、アニメーションなし、秒なしの時計、時計は 1 分更新、通知確認は 30 秒間隔、更新は 5 分以上になります。選択はブラウザーに保存され、`?profile=standard` で解除できます。指定がなければ `(monochrome)` や `(update: slow)` の画面で自動的に使われます。

IoT などの固定表示では、エディターが作る `layout` を使わず、短い読みやすい指定でレイアウトを選べます。`/desk?widgets=clock,next,tasks&cols=1&profile=eink&refresh=300`（ウィジェット名は `clock`、`next`、`calendar`、`tasks`、`status` など、`cols` は 1〜4、`refresh` は 10〜86400 秒）。`/desk?display=eink-small`、`wall-large`、`clock-only` で組み込みプリセットを選べます（`eink-small` は電子ペーパー表示も有効にします）。`layout` が指定されていればそちらが優先され、不正な値は無視されて既定になります。URL で選んだレイアウトや表示はブラウザーに保存されません。

読み取り専用の簡易画面は `/display`（または `/display?lang=ja`）で開きます。自己完結した小さなページが `GET /api/display/v1/snapshot` から上限付きスナップショットを取得します。初期表示はタイトル、時計、日付、次の予定、現在の状態、次のアクション、更新時刻です。既定ではタスクを最大5件、予定は7日先まで確認し、データは5分ごとに再取得します。`area` または `saved_view` クエリで他の Web 画面と同じ読み取り範囲を選べます。読み取り専用で、サーバー既存の認証に従います。

表示を調整するには、URLクエリまたはJSON設定ファイルの `web.display` を使います。設定例：

```json
{
  "web": {
    "display": {
      "title": "受付表示",
      "elements": ["title", "clock", "date", "next_event", "statuses", "tasks", "updated"],
      "refresh_seconds": 300,
      "task_limit": 5,
      "horizon_days": 7,
      "scroll_mode": "auto"
    }
  }
}
```

`elements` は `title`、`clock`、`date`、`next_event`、`statuses`、`tasks`、`updated` から表示するものを選びます。`title` は空欄なら言語に応じた既定タイトルです。`refresh_seconds` は30〜86400秒、`task_limit` は1〜8件、`horizon_days` は1〜14日です。`scroll_mode` は `auto`（通常のページスクロール）または `fit`（スクロールなし）です。`fit` は限られた画面高に合わせて余白と文字を縮め、長い項目は省略します。小さい画面では表示要素や件数を減らしてください。

```text
/display?lang=ja&show=clock,date,tasks,updated&title=受付&refresh=600&limit=3&horizon=14&scroll=fit
```

`show` は表示要素をカンマ区切りで指定します。`title`、`refresh`、`limit`、`horizon`、`scroll` はそれぞれ設定ファイルの値をそのURLだけ上書きします。範囲は設定と同じです。`area` と `saved_view` も併用できますが、両方を同時には指定できません。URLの設定は保存されません。JSON設定ファイルを変更した場合はWebサーバーを再起動してください。APIを直接呼ぶ場合、`limit` と `horizon` は省略時に `web.display` の設定値を使います。APIは表示内容が変わらないかを判定できる `revision` を返します。

v1 の JSON には `version`、ワークスペースの `date` と `timezone`、`evaluated_at`、`next_event`（該当なしは `null`）、上限付きの `statuses` と `tasks` 配列、解決済みの `scope`（該当なしは `null`）、`revision` が含まれます。予定・タスク・状態の文字列は表示用に長さを制限し、ソースパスや行番号は含めません。

マイコンや日本語フォントを持たない表示器向けに、完成した白黒 PBM P4
フレームを返す任意の画像APIがあります。

```text
/api/display/v1/image.pbm?width=240&height=320&margin=8&lang=ja&show=clock,date,tasks&limit=5&horizon=7
```

必要なサーバーだけに描画依存を追加します。

```sh
python -m pip install "lifetxt[web,display-image]"
# ソースからインストールする場合:
python -m pip install ".[web,display-image]"
```

`width` と `height` は必須で、それぞれ16〜1024です。積は320,000画素
（画素データ40,000バイト）以下にします。`margin` は既定値8、指定範囲は0〜64です。
小さい画面では余白を縮めて表示領域を残します。縦横は幅と高さの比率で決まり、
`lang` は `en` または `ja` です。`show`、`title`、`limit`、`horizon`、`area`、
`saved_view` は既存の表示設定と読み取り範囲に従います。長い行は末尾を省略記号で
切り、文字サイズは画面寸法に合わせます。小さい画面では後ろの行やセクションを
省略することがあります。

応答は `P4\n<width> <height>\n` のヘッダーに続いて、行ごとのパック済み画素です。
ビットは上位から並び、1が黒、0が白です。各行はバイト境界まで埋めます。
240×320の画素データは正確に9,600バイトです。応答には ETag と
`Cache-Control: private, no-cache` が付きます。次の取得で `If-None-Match` を
送ると、表示内容が変わらない場合は304になります。毎回全画面を返し、部分領域更新は
初期版に含みません。

Pillow は `display-image` extra の任意依存です。Noto Sans JP と Noto Sans
Symbols2 のフォント資産を SIL Open Font License の通知とともに同梱します。
extra が未導入の場合、画像APIは503を返します。認証はサーバー既存の境界に従います。
Bearer token をURLへ入れないでください。リモート接続はHTTPSを使い、サーバー証明書を
検証してください。共有 `api.token` をファームウェアへ埋め込まないでください。
端末専用の読み取り専用認証が使えるまでは、インターネット公開環境からの端末アクセスは
サポート対象外です。プライベートLAN内のクライアントからはAuthorization headerで
Bearer tokenを渡します。

```sh
curl -H "Authorization: Bearer $LIFETXT_API_TOKEN" \
  "https://lifetxt.example/api/display/v1/image.pbm?width=240&height=320&lang=ja" \
  --output display.pbm
```

簡易ブラウザー画面は、キオスク表示に対応するブラウザーを実行できる端末を対象とします。Raspberry Pi の現行キオスク案内は Chromium または Firefox に Pi 3 以降・RAM 1 GB 以上を指定しています。Raspberry Pi Zero 2 W は RAM 512 MB のため、この画面の対応対象には含めません。Zero 2 W のブラウザー動作は未検証です。API は将来の非ブラウザー表示クライアントでも利用できます。

## クエストと集中管理 (`/game`)

`/game?lang=ja` を開き、設定でクエスト機能を有効にして保存します。集計対象は担当者のない項目、指定した担当者・所有者、閲覧可能な全項目から選べます。設定はブラウザーごとに保存されます。共有端末では対象範囲に注意してください。

ID と `done:` のある完了済みタスクは既定で 15 XP、習慣は実施日ごとに 10 XP、最小版は半分です。休息日は加点しません。予定の登録や参加だけでは加点しません。重複 ID、日時不明、未来日の完了は集計から除外します。完了を取り消すと XP は再集計されます。配点を変更すると過去の表示も変わります。レベルは既定で 100 XP ごとに上がります。

クエストには期限が今日以前のタスクと、今日の実施・休息が未記録の習慣が表示されます。項目のリンクから通常の Web UI で詳細を開けます。実績と XP 履歴は現在の記録から計算されます。

**ポモドーロ・集中管理** から Desk の集中プリセットを開きます。集中・短い休憩・長い休憩の時間設定、開始、一時停止、再開、停止が使えます。完了した集中セッションの記録は既存の Desk の仕組みに従います。

Desk の **設定 → 画面構成** で「クエストの成長」「クエスト」を追加できます。既存の「集中作業」ウィジェットも利用できます。クエスト機能を無効にしても通常の Desk と集中機能は利用できます。

### 分野・目標・週間クエスト・報酬

`/game` の詳細設定で分野名と `project:`、`tag:` の値を登録します。値はカンマ区切りで入力し、上から順に完全一致を評価します。各完了記録の XP は最初に一致した分野だけに加算されます。分野を展開すると記録と一致した値を確認できます。

目標に既存のタスクまたはノートを追加します。目標自身がタスクの場合はそれも含め、`parent:` の子項目、`depends_on:` の参照先、`blocks:` で対象を指す項目をたどります。取消済みタスクは除外し、各タスクを一度だけ数えます。展開すると分子・分母の対象と未解決・循環参照を確認できます。未解決参照がある場合の割合は解決できたタスクのみを対象とします。

週間クエストは月曜から当日までの XP と完了タスク数を表示します。目標値を変更できます。報酬名と必要な累積 XP を登録すると、達成後に手動で取得できます。取得しても XP は減りません。任意のアバターは取得時に短い演出を表示し、端末の動きを減らす設定を尊重します。

詳細設定と取得記録はブラウザー内で集計対象ごとに保存されます。標準 Web の共同利用ログインが有効な場合は利用者とワークスペースごとにも分離します。ブラウザーの保存データを削除すると設定も失われます。元の記録や権限は変更しません。Desk の画面構成から「週間クエスト」「分野別の成長」「目標の進捗」を追加できます。

Desk の **設定 → 画面構成 → プリセット → クエスト** で、成長・週間クエスト・分野・目標・タスク・集中作業・習慣・カレンダーを配置できます。`/desk?lang=ja&preset=game` からも開けます。集計には先に `/game` でクエスト機能を有効にしてください。

クエスト、目標の関連タスク、分野の記録から項目の詳細をその場で開けます。Desk では既存の詳細ダイアログから権限に応じて編集できます。クエストページの詳細は閲覧用で、必要に応じて通常の画面を開けます。リンクの新しいタブで開く操作も利用できます。

トップの **機能一覧 → 振り返り → クエスト** からクエスト画面を開けます。クエスト画面の「トップへ戻る」で戻れます。Desk 上部のゲームリンクは省き、クエストウィジェット内に導線を残しています。


### Desk: 次の一手・今日の流れ・空き時間

Deskに任意のウィジェット `nextaction`（次の一手。ワンタップで開始/完了）、`todayflow`（今日のDaily Flow、読み取り専用）、`freeband`（読み取り専用の `GET /api/freebusy` による空き時間）を追加しました。終日（日付のみ）の予定は空き時間を減らしません。空き枠から作る予定は通常の `[ ]` 状態で記録されます。
