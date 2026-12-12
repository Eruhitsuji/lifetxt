# v1.0.5.2

v1.0.5.1 以降に main にマージされた変更の概要です。

## 主な変更

- **Desktop**: 専用設定画面からローカル起動画面、最前面表示、ウィンドウ位置・サイズ、トレイ常駐、ログイン起動を設定できます。ローカル Desk のデザインをワークスペース単位で保存し、サーバーポートが変わっても復元します。バックグラウンド通知、通知音、端末時刻による通知を控える時間帯、接続先プロファイル、接続確認、起動時接続先、再接続、ローカルへの復帰に対応します。更新確認は公式ダウンロードへの案内で、自動インストールは行いません。Linux では利用可能なトレイがなければ閉じる際に終了し、非表示中にトレイが失われれば画面を復帰します。([#2004](https://github.com/Eruhitsuji/lifetxt/pull/2004)、[#2011](https://github.com/Eruhitsuji/lifetxt/pull/2011)、[#2013](https://github.com/Eruhitsuji/lifetxt/pull/2013))
- **Desk ウィジェット**: タスク・記録の12種類、関係マップ、完了ヒートマップ、ダイアログ式アイテム投稿を追加しました。個別の表示名、アクセント色、余白、投稿フォームの初期種類を設定でき、一覧を名前で検索できます。([#1995](https://github.com/Eruhitsuji/lifetxt/pull/1995)、[#1997](https://github.com/Eruhitsuji/lifetxt/pull/1997)、[#1999](https://github.com/Eruhitsuji/lifetxt/pull/1999)、[#2001](https://github.com/Eruhitsuji/lifetxt/pull/2001)、[#2002](https://github.com/Eruhitsuji/lifetxt/pull/2002))
- **Desk 表示と配置**: スマホの移動操作、更新再試行、言語決定、小型グラフ、常時折りたたみ、間隔、デジタル・アナログ時計設定を改善しました。デザイン JSON に名前付きレイアウトや編集画面設定を含められます。([#1955](https://github.com/Eruhitsuji/lifetxt/pull/1955)、[#1956](https://github.com/Eruhitsuji/lifetxt/pull/1956)、[#1976](https://github.com/Eruhitsuji/lifetxt/pull/1976)、[#1978](https://github.com/Eruhitsuji/lifetxt/pull/1978)、[#1980](https://github.com/Eruhitsuji/lifetxt/pull/1980)、[#1993](https://github.com/Eruhitsuji/lifetxt/pull/1993))
- **Desk 日常操作**: スマホのクイック追加、状態変更と活動名表示、ポモドーロ操作・小型残り時間表示、ウィジェットのコピー別描画、カレンダー・時間配分、全体更新の読み取り共有を改善しました。([#1958](https://github.com/Eruhitsuji/lifetxt/pull/1958)、[#1960](https://github.com/Eruhitsuji/lifetxt/pull/1960)、[#1962](https://github.com/Eruhitsuji/lifetxt/pull/1962)、[#1964](https://github.com/Eruhitsuji/lifetxt/pull/1964)、[#1966](https://github.com/Eruhitsuji/lifetxt/pull/1966)、[#1968](https://github.com/Eruhitsuji/lifetxt/pull/1968)、[#1970](https://github.com/Eruhitsuji/lifetxt/pull/1970)、[#1972](https://github.com/Eruhitsuji/lifetxt/pull/1972)、[#1974](https://github.com/Eruhitsuji/lifetxt/pull/1974))
- **Web UI**: アイテムの種類選択を基本フィルターへ移し、一括解除、ブロック中条件の維持、Desk・Planner・State・Procedures の favicon 統一を行いました。CI で Chromium の Desk 回帰試験を必須化しました。([#1982](https://github.com/Eruhitsuji/lifetxt/pull/1982)、[#1984](https://github.com/Eruhitsuji/lifetxt/pull/1984)、[#1986](https://github.com/Eruhitsuji/lifetxt/pull/1986)、[#1988](https://github.com/Eruhitsuji/lifetxt/pull/1988)、[#1991](https://github.com/Eruhitsuji/lifetxt/pull/1991))

## 更新と検証

Core は `1.0.5.2`、Mini は Cargo の既存対応規則で `1.0.5+2` です。Desktop は既存の配布時版数変換、Editor は独立した版数を使用します。life.txt のデータ形式移行は不要です。Desktop 設定はインストール先とは別に保存されます。同じ配布経路を利用し、インストーラー実行前にアプリを終了してください。通知とトレイの対応は OS・セッションに依存します。

[配布ガイド](distribution.md) と [Desktop ガイド](../../desktop/README.md) を参照してください。正確な source SHA の main CI、14 target の preflight、公開承認、配布検証は [#2014](https://github.com/Eruhitsuji/lifetxt/issues/2014) に記録します。全 OS の Desktop GUI 受入と外部の手動提出は別に記録します。

[全変更 (v1.0.5.1...v1.0.5.2)](https://github.com/Eruhitsuji/lifetxt/compare/v1.0.5.1...v1.0.5.2)
