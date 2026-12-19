# 接続プロファイルの静的評価

#2089 のコード調査と読み取り専用評価の境界です。実機の安全性、証明書、認証、VPN の稼働を証明するものではありません。

## 評価対象

| 接続 | 構成と確認事項 |
| --- | --- |
| loopback | アプリを `127.0.0.1` に限定。ローカルプロセスからのアクセスも確認する。 |
| SSH トンネル | アプリは loopback。SSH の認証、転送先、待受範囲を実機で確認する。 |
| LAN HTTPS | アプリは loopback。限定したプロキシ待受、TLS、認証、ファイアウォールを確認する。 |
| VPN HTTPS | LAN の確認に加え、VPN アドレスとプロキシ待受、起動順序を確認する。 |
| 公開 HTTPS | TLS、認証、公開範囲の審査と明示的な公開承認が必要。静的評価では許可しない。 |

`lifetxt._connection_profile_review._assess_connection_profile` は既存設定と宣言されたプロキシ情報を検査し、理由コードと実機確認項目を返します。秘密値や設定値を結果に含めません。結果は `blocked` または `review-required` で、常に `apply_allowed: false` です。サービス操作や通信は行いません。

## 宣言値と実機検証

外部 HTTPS の評価には `web.bind`、`web.allowed_hosts`、`remote.enabled`、`remote.browser_ui`、principal の `token_env` 宣言を使用します。環境変数の値は読みません。追加の `remote.allowed_origins` がある場合は HTTPS と Host 許可リストとの整合を確認します。

プロキシ情報には origin、待受アドレス、直近の接続元、転送ヘッダー方針、TLS・認証・ファイアウォールの確認状況を指定します。これらは申告値です。実機では次を別に確認してください。

- `serve` の実際の bind、アプリへの直接到達、全経路の認証と書き込み拒否、Host/Origin の照合。
- 直近のプロキシだけを信頼し、転送ヘッダーを外部入力から上書き・除去すること。ローカル接続元を信頼すると、他のローカルプロセスも同じ接続元になり得る。
- 証明書の信頼・更新、ファイアウォール、VPN ACL、再起動後の実際の待受。
- VPN 固定アドレスで待ち受ける場合は、そのアドレスが利用可能になる順序を確認する。systemd の `network-online.target` は個別 VPN アドレスの存在を保証しない。[systemd の説明](https://systemd.io/NETWORK_ONLINE/)
- nginx の既存生成はプレースホルダーの確認が必要。Apache/Caddy と VPN は手動構成を含み、専用生成・実機試験は別作業。

静的評価の成功は認証・TLS・VPN の実証になりません。公開、設定適用、サービス変更には Security/Operations と所有者の承認が必要です。
