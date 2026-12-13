# v1.0.5.3

## 主な変更

- **定期レポート**。メールに `email.layout: "structured"` を設定すると、レポート名・対象期間・タイムゾーンが明記された検索しやすい Markdown 形式で届きます。Report v2 の `planning` セクションを追加すると、直近の予定、作業予定、超過・今後の期限、ブロック中のタスク、次の行動を含められます。配信内容は `lifetxt report send <profile> --previous --dry-run` で確認できます。[レポートガイド](reports.md)、[#2018](https://github.com/Eruhitsuji/lifetxt/pull/2018)、[#2021](https://github.com/Eruhitsuji/lifetxt/pull/2021)
- **Desktop**。**Desktop → Settings → Language** で日本語・英語・システム言語を選べます。**Desktop → Notifications** は現在の接続先の通知一覧を開きます。Windows ではインストーラー・アンインストーラー・同梱実行ファイルに lifetxt アイコンを使用し、トレイを利用できるときだけウィンドウを隠します。アプリ終了時には同梱プロセスとその子プロセスも停止します。[Desktop ガイド](../../desktop/README.md)、[#2019](https://github.com/Eruhitsuji/lifetxt/pull/2019)
- **MCP**。クライアント設定の生成時に、入力ファイルと異なる書き込み先を指定しても、その指定を保持します。SSH 経由でプライベートサーバーに読み取り専用で接続する手順も整備しました。[AI 連携ガイド](ai-integration.md)、[#2026](https://github.com/Eruhitsuji/lifetxt/pull/2026)
- **Web UI・API**。Windows で添付ファイルのアップロードが失敗する問題を修正し、同じ ID での再試行をテストしました。リビジョンの `required` モードでは、リビジョン取得時の互換 Cookie 発行を停止しました。対象の書き込みには引き続きリビジョンが必要です。Planner の CI テストでは Chromium の DevTools ページの準備完了を待つようにしました。[リビジョン API ガイド](public-surface-revisions.md)、[#2022](https://github.com/Eruhitsuji/lifetxt/pull/2022)、[#2024](https://github.com/Eruhitsuji/lifetxt/pull/2024)、[#2029](https://github.com/Eruhitsuji/lifetxt/pull/2029)

## 更新と検証

Core は `1.0.5.3`、Mini の Cargo 版数は `1.0.5+3` です。Desktop は既存の配布時版数変換、Editor は独立した版数を使用します。life.txt の形式移行は不要です。Desktop を終了してから、現在と同じ配布経路で更新してください。

[配布ガイド](distribution.md) · [リリース追跡 Issue #2030](https://github.com/Eruhitsuji/lifetxt/issues/2030) · [v1.0.5.2 からの全変更](https://github.com/Eruhitsuji/lifetxt/compare/v1.0.5.2...v1.0.5.3)
