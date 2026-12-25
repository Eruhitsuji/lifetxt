# 外部サービス連携 — ローカルプレビュー

[English](../en/integrations.md)

外部連携共通基盤の初期機能です。明示的に指定したローカルファイルを固定の
アダプターで検査・変換します。ネットワーク通信、バックグラウンド処理、
認証情報の保存、アイテムや提案ファイルへの書き込みは行いません。
既存の `import`、`convert`、`sync-ics`、Inbox コマンドは従来どおりです。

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

## 今後の拡張

[#2190](https://github.com/Eruhitsuji/lifetxt/issues/2190) を参照してください。
接続設定・同期状態・実行履歴、Inboxの並行登録と復旧、既存ICS同期の管理統合、
Web/API、認証済み外部接続、自動確定は個別のレビュー対象です。
初期版はネットワーク同期、スケジューラ、外部プラグインSDKではありません。
