# v1.0.5.4

## 主な変更

- **Web UI**。Planner に今日の重点タスク、実行予定の個別確認、習慣の再開案内と週次の日別結果を追加しました。統計の日付をワークスペースのタイムゾーンに合わせ、Graph の関係一覧検索とラベル表示、Kiosk の閲覧位置、Quick Capture の入力保持を改善しました。[#2047](https://github.com/Eruhitsuji/lifetxt/pull/2047) [#2051](https://github.com/Eruhitsuji/lifetxt/pull/2051) [#2053](https://github.com/Eruhitsuji/lifetxt/pull/2053)
- **Desktop**。Windows トレイに新着通知のマークを表示し、現在の接続先の通知一覧を開けます。[#2035](https://github.com/Eruhitsuji/lifetxt/pull/2035)
- **セキュリティ**。個人 workspace の保存先分離、Web・Remote ログイン制限、nginx 設定の保護、単独 Web の Origin 検証、Desktop 接続先の制限、独立した監査権限を強化しました。既存配置の設定は別途確認してください。[#2069](https://github.com/Eruhitsuji/lifetxt/pull/2069) [#2082](https://github.com/Eruhitsuji/lifetxt/pull/2082)
- **サーバー運用**。ローカルサーバーの一括セットアップ、AWS EC2 手順、構築プロファイルのプレビュー、バックアップ隔離検証、メール watcher、ICS 同期の検証と接続方式の評価を整備しました。メール watcher は明示的な設定が必要です。[#2056](https://github.com/Eruhitsuji/lifetxt/pull/2056) [#2122](https://github.com/Eruhitsuji/lifetxt/pull/2122) [#2139](https://github.com/Eruhitsuji/lifetxt/pull/2139) [#2141](https://github.com/Eruhitsuji/lifetxt/pull/2141)

## 更新

Core は `1.0.5.4`、Mini は `1.0.5+4` です。既存データの形式移行は不要です。更新前にバックアップを取得し、既存の配布経路で更新してください。サーバー設定の変更は適用前に手順を確認してください。

[配布ガイド](distribution.md) · [リリース追跡 #2142](https://github.com/Eruhitsuji/lifetxt/issues/2142) · [全変更](https://github.com/Eruhitsuji/lifetxt/compare/v1.0.5.3...v1.0.5.4)
