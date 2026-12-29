# v1.0.5.7

## 主な変更

- **Desk と軽量表示**。ウィジェットのローテーション、未配置ウィジェットの選択、表示 URL プリセット、複数端末向け表示を拡張しました。軽量 `/display` と設定可能な表示要素、PBM 画像 API を追加しました。[#2239](https://github.com/Eruhitsuji/lifetxt/pull/2239) [#2248](https://github.com/Eruhitsuji/lifetxt/pull/2248) [#2244](https://github.com/Eruhitsuji/lifetxt/pull/2244) [#2255](https://github.com/Eruhitsuji/lifetxt/pull/2255)
- **統計と操作性**。経過時間の傾向、集中セッションの集計、グラフのキーボード操作を改善しました。iPhone 等の画面サイズ変更時に Desk の下端スクロールを保つ修正も含みます。[#2232](https://github.com/Eruhitsuji/lifetxt/pull/2232) [#2235](https://github.com/Eruhitsuji/lifetxt/pull/2235) [#2230](https://github.com/Eruhitsuji/lifetxt/pull/2230) [#2252](https://github.com/Eruhitsuji/lifetxt/pull/2252)
- **Python API**。公開ライブラリ API、ローカル `LifeFile`、スケジュール・統計・レポート、明示的な workspace と Remote client を追加しました。[#2257](https://github.com/Eruhitsuji/lifetxt/pull/2257) [#2259](https://github.com/Eruhitsuji/lifetxt/pull/2259) [#2261](https://github.com/Eruhitsuji/lifetxt/pull/2261)
- **連携とチェッカー**。ICS の UID 重複を抑え、メール・健康データの取り込みを追加しました。JavaScript 静的チェッカーの Core 互換性と診断形式も拡張しました。[#2202](https://github.com/Eruhitsuji/lifetxt/pull/2202) [#2207](https://github.com/Eruhitsuji/lifetxt/pull/2207) [#2213](https://github.com/Eruhitsuji/lifetxt/pull/2213) [#2215](https://github.com/Eruhitsuji/lifetxt/pull/2215)
- **Desktop と CI**。終了・接続まわりの信頼性を改善し、macOS CI の未起動ジョブ再試行を追加しました。[#2241](https://github.com/Eruhitsuji/lifetxt/pull/2241) [#2226](https://github.com/Eruhitsuji/lifetxt/pull/2226)

## 更新

Core は `1.0.5.7`、Mini は `1.0.5+7` です。life.txt 形式の移行は不要です。更新前にバックアップを取得してください。

[配布ガイド](distribution.md) · [リリース追跡 #2262](https://github.com/Eruhitsuji/lifetxt/issues/2262) · [全変更](https://github.com/Eruhitsuji/lifetxt/compare/v1.0.5.6...v1.0.5.7)
