# v1.0.5.1

v1.0.5 以降に main へ取り込まれた主な変更です。

## 主な変更

- **Desk** のウィジェットをグリッド上で配置・リサイズできるようになり、PC とスマートフォンごとに表示を調整できます。カレンダーの日・週・月表示、タスクボード、優先度マトリクス、時計、タイマー、検索、コマンドなどを追加・拡充しました。レイアウトは JSON でエクスポート・インポートできます。([#1829](https://github.com/Eruhitsuji/lifetxt/issues/1829), [#1915](https://github.com/Eruhitsuji/lifetxt/pull/1915), [#1932](https://github.com/Eruhitsuji/lifetxt/pull/1932))
- **Personal Context** で再確認が必要な項目に絞り込めます。選択した項目を一括で「まだ正しい」と再確認するときの送信エラーも修正しました。([#1942](https://github.com/Eruhitsuji/lifetxt/pull/1942), [#1946](https://github.com/Eruhitsuji/lifetxt/pull/1946))
- **Items** で選択した life.txt レコードを QR コードで共有できます。読み取った内容は一括入力のプレビューで確認してから取り込めます。([#1948](https://github.com/Eruhitsuji/lifetxt/pull/1948))
- **公式サイト** の JavaScript チェッカーで、複数ファイル、階層や参照、日時、JSON detail、添付ファイルなどの検証範囲を拡張しました。Quick Capture の練習ページも追加しました。([#1731](https://github.com/Eruhitsuji/lifetxt/issues/1731), [#1802](https://github.com/Eruhitsuji/lifetxt/pull/1802), [#1714](https://github.com/Eruhitsuji/lifetxt/pull/1714))
- **Agent Skills** として、形式・意味論・検索・変更・振り返り・プライバシーに関するプロバイダー非依存のガイドを公開しました。([#1950](https://github.com/Eruhitsuji/lifetxt/pull/1950))

## 更新と検証

Core の公開版は `1.0.5.1` です。Mini の Cargo 版数は既存の対応規則に従い `1.0.5+1` です。Desktop は配布物生成時に版数を反映し、Editor は独立した版数を使用します。この更新に伴う life.txt データの移行は不要です。

更新手順は [配布ガイド](distribution.md) を参照してください。全14ターゲットの preflight、公開承認、配布先の検証は [#1952](https://github.com/Eruhitsuji/lifetxt/issues/1952) で追跡します。

[全変更（v1.0.5...v1.0.5.1）](https://github.com/Eruhitsuji/lifetxt/compare/v1.0.5...v1.0.5.1)
