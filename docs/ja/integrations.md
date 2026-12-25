# 外部サービス連携 — ローカルプレビューと候補登録

[English](../en/integrations.md)

外部連携共通基盤の初期機能です。明示的に指定したローカルファイルを固定の
アダプターで検査・変換します。ネットワーク通信、バックグラウンド処理、
認証情報の保存は行いません。preview は書き込みを行わず、明示的な候補登録は下記の操作で実行します。
既存の `import`、`convert`、`sync-ics`、Inbox コマンドは従来どおりです。

## 最小の共通連携範囲

最小実装では、明示選択したローカルファイルを固定アダプターでpreviewし、
ワークスペース単位の無効状態プロファイルで明示stageを制御します。候補は
専用Inboxで確認し、accept/rejectと再送レシートまで同じ共通経路で扱います。
EML、EML本文、Apple Health日別集計、ICS、JSON、CSVは同じプロファイルと候補経路を利用します。previewとstageは
life.txtを変更せず、acceptだけが既存のrevision確認付きwriterに進みます。

メールとApple Healthはユーザーが選んだファイルだけを処理します。メールサービスや
HealthKitへの接続、外部API、定期実行、自動同期、双方向同期は標準機能に含みません。

```sh
lifetxt integration list
lifetxt integration preview calendar.ics --adapter ics
lifetxt integration preview mail.eml --adapter eml --show-candidates
lifetxt integration preview export.xml --adapter apple-health-xml
lifetxt integration preview mail.eml --adapter eml-text --show-candidates
lifetxt integration preview export.xml --adapter apple-health-daily --show-candidates
```

対応アダプターは life、json、jsonl、csv、ics、markdown-task-list、todo、
eml、eml-text、apple-health-xml、apple-health-daily です。形式を明示的に指定します。既定のJSONには件数・
診断コードを表示し、アイテム候補のレコード本文は `--show-candidates` で
明示表示します。出力は個人情報を含み得るため、ログやAI、外部サービスへの
意図しない転送を避けてください。プレビューは取り込みの承認でも、
ワークスペース全体の重複・参照・認可チェックでもありません。

`eml` は互換用の件名のみの候補です。`eml-text` は単一の有効な Subject を
未完了タスクのタイトルにし、MIMEでデコードした `text/plain` 本文を `body:` に
含めます。HTML、添付ファイル、リンク先、ネストした `message/*` パート（転送メールの
`message/rfc822` を含む）は候補に含めません。Fromを認証済み利用者と
扱ったり、送信日を期限にしたりもしません。本文は機微情報として扱われ、
`--show-candidates` を付けた場合だけCLI出力に含まれます。

`apple-health-xml` は従来どおり件数・日付範囲のインベントリ専用です。
`apple-health-daily` は Apple Health の展開済みXMLにある HealthData 直下の
Recordを、種類・各サンプルの `startDate` に書かれた日付部分（そのサンプル自身の
タイムゾーンオフセット）・単位ごとにまとめてNote候補にします。UTCや共通の
タイムゾーンへ変換してから集計することはありません。数量型はサンプル数、合計、
平均、最小、最大を含み、その他のRecordは件数と期間の合計だけを含みます。
元サンプル値、端末名、sourceName、サンプル識別子は候補へ残しません。
ただしグループ内のサンプルが1件だけの場合、集計値がそのサンプル値と一致する
ことがあります。健康判断や推奨は行いません。

日別集計も健康情報です。stageすると集計候補がローカルの候補キューに保存され、
acceptすると集計値がlife.txtに書き込まれます。以後はワークスペースの通常の
バックアップ、共有、出力、削除ポリシーが適用されます。候補を確定する前に内容と
保存先を確認してください。previewのみでは保存しません。ZIPではなく展開したXMLを
指定してください。

入力上限は8 MiB、候補は2,000件です。健康XMLは要素100,000件、深さ32、
Record種類256、日別集計2,000件、メールのヘッダー部分は64 KiB、本文は64 Ki文字を上限とします。
XMLの外部DTDやエンティティ宣言を拒否します。不正な入力や上限超過を
本文をエラーに出さず拒否し、出力を黙って切り捨てません。
ネイティブ形式のdirectiveは従来の明示的なimport経路を利用してください。

## 接続プロファイルと明示的なInbox登録

先に現在のワークスペースの設定で書込み先 `write_file` を指定します。
名前付きワークスペースでは宣言済みの書込み可能ソースを使用します。
PROFILE / PROPOSAL は実際に返されたID、GEN は enable で返る整数の世代番号
に置き換えてください。各コマンドはJSONを返します。

```sh
lifetxt integration profile-create --adapter eml
lifetxt integration profiles
lifetxt integration enable PROFILE
lifetxt integration stage PROFILE forwarded.eml --generation GEN
lifetxt integration proposals PROFILE --show-candidates
lifetxt integration receipts PROFILE
lifetxt integration accept PROFILE PROPOSAL --generation GEN
# 承認しない場合
lifetxt integration reject PROFILE PROPOSAL --generation GEN
lifetxt integration disable PROFILE
```

本文つきメールには `--adapter eml-text`、日別Health集計には
`--adapter apple-health-daily` を指定してプロファイルを作ります。
Healthの日別集計候補もstage後に確認し、明示acceptするまでlife.txtには書き込まれません。

プロファイルの初期状態は無効です。有効/無効の変更時に世代番号が増加します。
異なるワークスペース・書込み先、無効化されたプロファイル、古い世代では
候補登録・承認を拒否します。既存Inboxの仕組みを利用しますが、候補は
ワークスペース専用キューに隔離されるため、従来の `proposal list` ではなく
`integration proposals` で確認します。stage では life.txt に書き込まず、
明示的な accept で確定、reject で拒否します。候補本文は
`--show-candidates` の明示指定時のみ表示します。ICS/CSV等も同様に利用できます。

保存先は書込み先の親ディレクトリ配下
`.cache/lifetxt/integration/<scope-digest>/` です。profiles.json はプロファイルID、
アダプター、世代、状態、取込レシートだけを保存し、proposals.json は明示的に
登録した正規化候補とInboxの復旧情報を含みます。元ファイル、認証情報、
元ファイルパス、元メールファイル、Healthの元サンプルは保存しません。本文つきメールと
Health日別集計は候補をstageした場合に限り候補として保存し、accept時にはlife.txtへ書き込みます。
POSIXでは専用ディレクトリと
ファイルのプライベート権限を確認し、WindowsではOSアカウントのACLに依存します。
暗号化やリモート認証ではありません。キャッシュ・バックアップ・表示された候補を
適切に保護してください。

同じ世代の完全に同じ正規化スナップショットは再送しても同じ候補IDを返します。
ICSはVEVENTのUIDでもプロファイル内重複を判定します。別イベントが追加された
カレンダーを再取り込みしても、既に登録したUIDは再利用し、新しいUIDだけを候補に
追加します。既存UIDのタイトル・日時などが変わっている場合は競合で停止します。
この取込経路は変更・削除の同期を行いません。既存イベントの正本同期には既存の
sync-icsを利用してください。ICSでは各VEVENTに一意なUIDが必要です。
レシート保存に失敗した場合の再実行も対象です。他の形式は同一世代の完全に同じ
正規化スナップショットを重複判定します。ダイジェストは暗号化ではありません。
上限は64プロファイル、各512レシート、メタデータ8 MiB、候補キュー32 MiBで、
自動削除せず上限超過時は拒否します。レシートがあるのに候補キューが欠落・破損
している場合も拒否します。

一度に複数候補を登録した場合、最初の承認で対象ファイルのrevisionが変わるため、
後続候補は古くなることがあります。実際のlife.txtを確認し、
`integration proposals PROFILE --show-candidates` の target_revision を参照し、
適切な場合のみ accept に `--expected-revision REVISION` を指定して再確認します。
暗黙的な再ベースは行いません。無効化後や古い世代の候補は自動承認されません。

## 障害復旧・残る拡張

承認中断時は対象識別子と書込み前後のハッシュのみを候補に記録します。
同じ承認を再試行すると、書込み後のハッシュなら二重追記せず確定、書込み前なら
再試行、それ以外は結果不明として停止します。未解決の状態で候補ファイルを編集・
旧バージョンへ戻さないでください。別の操作が以前のバイト列を完全に復元した場合や
外部変更を含む任意の障害に対するexactly-once保証ではありません。

受信メールサービスへの直接接続、外部API、HealthKit、定期スケジューラ、
provider固有の差分cursor、双方向同期、自動承認は対象外です。既存ICS同期は変更しません。
[#2190](https://github.com/Eruhitsuji/lifetxt/issues/2190) を参照してください。
