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
EML、ICS、JSON、CSVは同じプロファイルと候補経路を利用します。previewとstageは
life.txtを変更せず、acceptだけが既存のrevision確認付きwriterに進みます。

Apple Health XMLは件数と日付範囲のインベントリ表示に限定し、健康値や集計を
候補・プロファイル・レシートへ保存できません。Apple Healthの実データ取り込み、
メールサーバ/Gmail/Graph、外部API、定期実行、双方向同期はこの最小範囲に含みません。
それらには認証・権限・健康データの保存/削除/バックアップ契約が別途必要です。

```sh
lifetxt integration list
lifetxt integration preview calendar.ics --adapter ics
lifetxt integration preview mail.eml --adapter eml --show-candidates
lifetxt integration preview export.xml --adapter apple-health-xml
```

対応アダプターは life、json、jsonl、csv、ics、markdown-task-list、todo、
eml、apple-health-xml です。形式を明示的に指定します。既定のJSONには件数・
診断コードを表示し、アイテム候補のレコード本文は `--show-candidates` で
明示表示します。出力は個人情報を含み得るため、ログやAI、外部サービスへの
意図しない転送を避けてください。プレビューは取り込みの承認でも、
ワークスペース全体の重複・参照・認可チェックでもありません。

EML は単一の有効な Subject から未完了タスク候補を作ります。送信者を認証済み
の利用者として扱ったり、送信日を期限にしたりしません。本文・HTML・添付・
リンクは処理しません。確認後、必要なものだけ既存の手動追加やInboxへ進めます。

Apple Health XML は HealthData 直下の Record の種類、件数、開始日の範囲のみを
表示します。この情報自体も機微です。サンプル値の出力・保存は行わず、
`item_count` は0、`source_record_count` は確認したレコード件数です。
健康データ集計やワークアウト処理、健康判断は行いません。ZIPではなく展開した
XMLを指定してください。大規模なエクスポートは初期版の上限により対象外となります。

入力上限は8 MiB、候補は2,000件です。健康XMLは要素100,000件、深さ32、
Record種類256、メールのヘッダー部分は64 KiBを上限とします。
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

プロファイルの初期状態は無効です。有効/無効の変更時に世代番号が増加します。
異なるワークスペース・書込み先、無効化されたプロファイル、古い世代では
候補登録・承認を拒否します。既存Inboxの仕組みを利用しますが、候補は
ワークスペース専用キューに隔離されるため、従来の `proposal list` ではなく
`integration proposals` で確認します。stage では life.txt に書き込まず、
明示的な accept で確定、reject で拒否します。候補本文は
`--show-candidates` の明示指定時のみ表示します。ICS/CSV等も同様に利用でき、
Apple Healthは引き続きインベントリのpreview専用です。

保存先は書込み先の親ディレクトリ配下
`.cache/lifetxt/integration/<scope-digest>/` です。profiles.json はプロファイルID、
アダプター、世代、状態、取込レシートだけを保存し、proposals.json は明示的に
登録した正規化候補とInboxの復旧情報を含みます。元ファイル、認証情報、
元ファイルパス、メール本文、健康値は保存しません。POSIXでは専用ディレクトリと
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

受信メールサーバ・外部API・HealthKit・定期スケジューラ・provider固有の差分cursor、
双方向同期、自動承認は対象外です。既存ICS同期は変更しません。
[#2190](https://github.com/Eruhitsuji/lifetxt/issues/2190) を参照してください。
