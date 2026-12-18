# lifetxt サーバー構築・運用オプションマトリクス（調査版）

> 調査基準: 2026-12-18 の main `7b6fdd3d`。**コード・ドキュメントの静的調査**であり、すべての構成の実機検証ではない。個人のサーバーIP・メールアドレス・トークン・証明書は掲載しない。
>
> 関連 Issue: [#2083](https://github.com/Eruhitsuji/lifetxt/issues/2083) / [#2054](https://github.com/Eruhitsuji/lifetxt/issues/2054) / [#2058](https://github.com/Eruhitsuji/lifetxt/issues/2058) / [#2063](https://github.com/Eruhitsuji/lifetxt/issues/2063)。

## 1. 判定方法と設計原則

**選択軸は独立**: 設置場所（同一PC/常時稼働/VM）× 接続方式（localhost/LAN HTTPS/VPN/SSH/公開HTTPS）× Proxy・認証 × バックアップ先 × 追加機能（メール通知/レポート/外部カレンダー同期）× 利用人数。

| 判定 | 意味 |
| --- | --- |
| **A 自動生成** | 現行の `server-init` / `local_server.py` が**一部または全部の構築成果物**を生成する。外部認証・証明書・DNS・バケットまで自動とは限らない。 |
| **B 手動連携** | lifetxt が使える既存インターフェースがあるが、OSや外部サービスのセットアップが必要。 |
| **C 要追加実装** | 要望どおりの統合プロファイル/自動生成はまだ提供されていない。 |
| **D 非推奨/審査** | 既定の構築では選ばない。採用には安全性の検証と明示承認が必要。 |

**既定値**は非公開・loopback限定、メール送信なし、外部同期なし、外部ストレージ送信なし。公開アクセス、資格情報を使う接続、クラウド課金、OS権限の変更をデフォルトで有効にしない。構築のplan/dry-runを先に表示する。

## 1.1 最初に選ぶ構築モード（#2054を正式に包含）

構成選択の第一段階では、**初心者向けの「簡単ローカル」**を通常の入口として提供し、利用目的に応じて「常時稼働」「クラウド」「複数人」に進める。これは将来の統合ウィザードの**設計方針**であり、現状では2つの異なる構築コマンドがある。

| モード候補 | 主な利用者・利用方法 | 現行の構築方法 | 許可・制約 |
| --- | --- | --- | --- |
| **簡単ローカル（初期推奨 / #2054）** | Ubuntu/Linuxで自分のPCから使う初心者 | `python3 scripts/local_server.py`（**A**） | 非特権・systemd **ユーザー**サービス、`127.0.0.1:8000`、ログイン時起動。独立の専用サーバーや外部接続に自動変換しない。 |
| 専用ホームサーバー | 常時稼働・別端末から利用 | `lifetxt server-init --server-config server-init.json`（**A+B**） | systemd **システム**サービス。root権限が必要な生成物は明示プレビュー/承認。LAN・VPN・HTTPS・認証の設定は別作業。 |
| クラウドVM | AWS等で常時稼働 | [AWS EC2ガイド](aws-ec2.md)＋`server-init`（**B**） | クラウド資源、料金、IAM、ネットワーク入口は外部で構築。 |
| 複数人・共有利用 | 個人/共有データを分離 | Remote認証・ワークスペースの構成（**B/要検証**） | 個別の認証/権限・監査・復元を検証する。単純なBasic認証の共有だけで済ませない。 |

### 簡単ローカルの既存運用契約（再利用・退行禁止）

Python 3.10以上、`venv`、Linuxのsystemdユーザーセッションが前提。#2054の1コマンドは内部で専用Python環境、非公開ワークスペース、ユーザーサービスを用意し、ブラウザーは同じPCから `http://127.0.0.1:8000/` を開く。初期データ保存先は `~/.local/share/lifetxt/local-server/`。**sudoを強制しない**、再実行でデータ/異なる既存unitを無断上書きしない、ポート衝突を表示するという既存契約を保つ。

```sh
python3 scripts/local_server.py
python3 scripts/local_server.py status
python3 scripts/local_server.py logs
python3 scripts/local_server.py backup
```

`start` / `stop` / `restart` もサブコマンドで利用できる。ここでの `backup` はユーザーのローカル作業領域をコピーする初心者向けのスナップショットであり、専用サーバーの `lifetxt-backup-v1` 定期アーカイブ、暗号化オフサイト転送や災害復旧を**自動的に有効にするわけではない**。詳細は[日本語Quickstart](../ja/distribution.md#ubuntu-でローカルサーバーを始める)を参照。

### 初心者モードでも独立して選べるようにする将来オプション

| 選択 | 簡単ローカルの現状 | 構成ウィザードでの方針 |
| --- | --- | --- |
| ローカル起動・ログ・手動バックアップ | **A** | 既存`local_server.py`を呼び出す。 |
| Google Drive・S3への定期転送 | **C** | 同一PCモードで自動生成されない。別途rclone資格情報・定期バックアップ・復元の選択肢を開発。 |
| メール通知 | **B/C** | CLI watcher自体は使用可能だが、この1コマンドでは専用の監視ユニット/SMTP設定は生成しない。 |
| メールレポート | **B/C** | CLIと既存本番`reporting`は使用可能だが、簡単ローカルの自動生成には含まれない。 |
| 外部ICS同期 | **B/C** | `sync-ics`は使えるが、簡単ローカル用のtimerと秘密情報保存の自動生成は別。 |
| VPN・LAN HTTPS・外部端末 | **C / 安全審査** | 初心者モードを無断で外部公開しない。必要なら専用サーバーの安全な構成手順へ誘導する。 |
| ログアウト後の常時稼働・複数人 | **C / 安全審査** | ユーザーサービスからシステムサービスへ無断変換しない。別途移行計画と個別権限を要求する。 |

**段階的な拡張と移行**: 将来のウィザードは、まず既存のユーザーサービス、データディレクトリ、バックアップ、Python環境とサービスの所有者を**読み取り専用で検出**し、移行先のsystemd単位・パス・データ権限・認証・必要な手動ステップをプレビューする。構成変更の前にバックアップと隔離領域への復元検証を要求し、停止順序・切替確認・ロールバックを計画する。**既存の`life.txt`を移動、上書き、削除したり、ローカルサービスを停止/外部公開したりする自動移行はまだ実装していない**。同一PC用の簡単な運用と、本番サーバーの複雑な依存設定を混同しない。

## 2. 設置場所とWebアクセス

| 選択 | 状態 | 実装・要件 |
| --- | --- | --- |
| 個人・同一Ubuntu/Linux PC | **A** | `python3 scripts/local_server.py` は自分のsystemdユーザーサービスとしてloopbackに起動。ログイン時に自動起動。 |
| Ubuntu専用サーバー | **A+B** | `lifetxt server-init` はアプリ設定、systemd、更新・バックアップ用の生成物をplan→適用。実際の入口のTLS/認証/VPNは別。 |
| AWS EC2・一般的なVM | **B** | Ubuntu運用方式を利用できるが、VM/IAM/VPC/ストレージ/課金は外部で用意。AWS版は[ガイド](aws-ec2.md)あり。 |
| Docker/Compose | **B** | [OCI配布](../ja/distribution.md)あり。`server-init`はコンテナ構成の自動プロビジョニングを行わない。 |
| 個人/少人数/複数人 | **B・要検証** | Remote認証・共有ワークスペースのロール/監査は存在。構築UIでの安全なユーザー初期登録・分離・復元単位は別の審査対象。 |

| 通信・保護方式 | 状態 | 注意事項 |
| --- | --- | --- |
| loopback HTTP（同一PC） | **A** | 他のローカルプロセスからの隔離・共有端末のログイン保護を自動保証しない。 |
| LANからのHTTP平文 | **D** | LAN限定やIP制限だけでは盗聴防止にならず、通常の書き込みWeb用途には不適。 |
| LAN HTTPS | **B** | 信頼可能な証明書、Host/Originの制御、認証、クライアント側のCA配布/証明書更新が必要。 |
| WireGuard VPN | **B** | VPNの設定はOS側。経路・鍵・Firewall・アクセス主体を別途確認。 |
| Tailscale等のVPN | **B** | Tailnet ACL・認証・HTTPS等は外部サービス側。`server-init`は設定を生成しない。 |
| VPN＋HTTPS | **B** | 複層の防御として利用可能。VPNだけでWebユーザー認可の代替としない。 |
| SSHトンネル | **B** | 限定的な管理者アクセスに適する。転送先はloopbackを維持。 |
| 公開ドメイン HTTPS | **B/D** | TLSだけでは不足。公開前にログイン/セッション/権限・Host/Origin・レート制限/監査・更新運用のセキュリティ審査が必要。 |
| nginx Proxy | **A+B** | `server-init.reverse_proxy.backend`は `none/nginx`。生成されたnginxのBasic Authを有効にするには資格情報、TLS証明書、動作検証が必要。 |
| Apache / Caddy等のProxy | **B/C** | 管理者による設定は可能だが、`server-init`に専用の設定生成・テストはない。 |
| 公開CA / DNS-01 / 独自CA | **B** | 鍵・DNS・証明書更新と端末側の信頼設定が必要。DNS-01は公開Webポートなしで検証できる場合がある。 |

**共通保護条件**: `lifetxt serve`は`127.0.0.1`で待受け、Proxyは外部Host/Portを検証し`Host` / `X-Forwarded-Host` / `X-Forwarded-Proto`を正規化する。`remote.trusted_proxies`は直接接続するProxy（例: IPv4 loopbackの`127.0.0.1/32`）だけを指定。Originの同一性/Host/権限/アップロードを実動作で確認する。

**systemd起動順序**: ProxyがVPNインターフェースの固定IPにbindする場合、VPNアドレス作成より先にProxyが起動すると`Cannot assign requested address`で失敗する。依存関係とOS再起動後の自動起動を確認。逆にloopback bind構成はこの特定の競合を避けやすい。

## 3. バックアップ保存先

| 保存先/方式 | 状態 | 現行機能と残る課題 |
| --- | --- | --- |
| 定期ローカル `.ltbackup` | **A** | `backup_schedule`でsources・interval・keep_lastを設定、systemd timer/serviceを生成。 |
| 外付けHDD、NAS、別サーバー | **B** | マウント、所有権、転送方法、切断時の失敗処理をOS側で設定。 |
| Google Drive | **A+B** | rcloneに設定した**単一target**へ転送可能。rcloneのOAuth設定はサービスユーザー側で別途実施。**2026年の重要な注意**: rclone公式は共有Google Drive `client_id`の2026年中の廃止を案内しており、独自`client_id`の使用を求めている。既存remoteの確認・移行・復元試験が必要（認証情報は共有しない）。 |
| Amazon S3/S3互換 | **A+B** | rcloneのS3 backendを単一targetに指定可能。バケット・IAM・請求・暗号化は外部構成。 |
| rclone crypt | **B** | 保存前暗号化remoteは手動で作成できる。`.ltbackup`アーカイブ自体はlifetxtで暗号化しない。 |
| S3 Versioning/Object Lock | **B** | 保存先の独立した保護機能。lifetxtが保持期間やObject Lockを自動構成するわけではない。 |
| Google Drive **かつ** S3への同時転送 | **C** | 現行`backup_schedule.remote`は `{"backend":"rclone","target":"..."}` という1転送先のみ。 |
| 遠隔側の世代整理・自動復元訓練 | **C** | 単一ファイル`copyto`であり遠隔`sync`しない。遠隔側の削除/保持は別、定期ダウンロード→verify→staging復元の自動化も未実装。 |

バックアップ対象は明示ファイルallowlist。全ワークスペース正本・生成データの扱いを確認する。**更新前バックアップ、日次バックアップ、別ホスト保管は異なる保護機構**。ローカル成功 ≠ 遠隔転送成功 ≠ 復元成功。鍵・シークレット・保持期限・コスト・災害復旧時の手順を別途検証。

## 4. 追加オプション（メール通知・レポート・カレンダー等）

| オプション | 状態 | 現行CLI/生成物 | 自動構築で追加したいこと |
| --- | --- | --- | --- |
| **メール通知** | **B/C** | `lifetxt notify ... --watch --email --email-to ...` は既存。SMTP値は`notifications.email.*`が指す環境変数から読み取る。 | 通知watcherのsystemd構成、適切なSMTP秘密情報の参照、状態/送信失敗診断、重複防止を構築選択肢に追加。ブラウザー通知とは分ける。 |
| **メールレポート** | **A+B** | `server-init.reporting.profiles/jobs`はタイマー/oneshotを生成。`send_email`と`environment_file`が既存。`server-report`で既存構成への追加も可能。 | 送信者・宛先・周期/タイムゾーン・公開範囲・テスト送信を案内。利用者ごとに内容を分離する場合は権限検証。 |
| **外部カレンダー同期** | **A+B/C** | `server-init.calendar_sync.enabled`で1つのICS取得timer/serviceを生成。`LIFETXT_GOOGLE_CAL_ICS`からURL取得、30分ごとに生成ファイルへ同期。 | ICS URLの秘密情報保護、複数ICSフィードや間隔・タイムゾーン・失効時の扱いを選択可能にする。ICS取込とGoogle/MicrosoftのOAuth API・双方向同期は別設計。 |
| ブラウザー・Desktop通知 | **B** | ブラウザー権限/OS通知/HTTPSの信頼が必要。メール通知とは異なる。 | 本物のブラウザー/Windows等で実機確認。 |
| AI分離ワークスペース | **A** | `ai_workspace.enabled` で分離書込先を生成可能。 | 共有データへのアクセス許可・監査は別。 |
| Gitコミット履歴 | **A** | `git_commit_worker`のtimer/serviceを生成。 | 別ホストへの災害復旧バックアップと混同しない。 |

**秘密情報の扱い**: SMTPのパスワード、OAuthの認証情報、private ICS URL、rclone設定、S3キー、Proxy鍵はGitHub、plan出力、チュートリアル中の実値として保存しない。環境ファイルは権限制限し、必要最小限のサービスアカウントで扱う。バックアップに秘密情報を含めるかは個別の復元/鍵管理計画が必要。

**スケジュールは別物**: メール通知は常駐watcher、メールレポートは定期job、外部カレンダー同期はtimer。更新時の停止/再開、メールの再送・二重配信、認証切れ、生成ファイル整合性、通知失敗をそれぞれ検証する。Webが停止してもレポートメールが届くことはあり得る。

## 5. 代表構成と検証ケース

| ケース | 通信 | バックアップ | オプション | 判定 |
| --- | --- | --- | --- | --- |
| P1 同一PC | loopback HTTP | ローカル | なし | **既定の初期導入** |
| P2 家庭内常時稼働 | WireGuard＋HTTPS＋Proxy認証 | ローカル＋Google Drive | 通知・レポート・ICS | **構成可能、外部設定必須** |
| P3 VPNなしの家庭 | LAN HTTPS＋Proxy認証 | ローカル＋S3/NAS | レポート・ICS | **条件付き・LAN経路要検証** |
| P4 公開HTTPS | 公開ドメイン＋HTTPS＋個別認証 | ローカル＋S3 | 通知・レポート | **公開前のセキュリティ審査必須** |
| P5 AWS VM | 非公開管理経路＋任意のHTTPS入口 | EBS＋S3 | レポート・ICS | **IAM・復元・費用の確認必須** |
| P6 複数人 | HTTPS＋アプリ権限・監査 | 個人/共有の分離＋オフサイト | 個人別通知・レポート | **権限・復元範囲の検証必須** |
| P7 安全でない構成 | 平文LAN公開＋無認証書き込み | 同一ディスクのみ | 任意 | **拒否または修正必須** |

## 6. 自動構築機能の次段階（別Issue化）

1. **構成選択/plan生成**: 選択をJSON等の構成プロファイルへ変換し、必要な前提条件、手動ステップ、成果物、危険な組み合わせの拒否、ドライラン/冪等性を検証する。VPNや公開IP・クラウド資源を勝手に作成しない。
2. **バックアップ複数転送先**: 既存単一rclone targetと後方互換。部分失敗、保持ポリシー、暗号化、ダウンロード検証、復元訓練の設計を先行。
3. **通知/レポート/ICS構築オプション**: 既存reportingとICS timerを再利用。メール通知watcherなど足りないsystemd生成のみを追加する。機密情報をコマンドやplanに出さない。
4. **通信/認証プロファイル**: 既存nginx生成を基準にSSH/WireGuard/Tailscale/Apache/Caddy等を調査。Host/Origin/証明書/公開ポートの安全条件とOS再起動時の順序を試験。
5. **構築後診断**: health、VPN/HTTPS、systemd、外部転送、メール・ICSの失敗を、本人が秘密情報を開示せず検査できるようにする。

各変更は個別Issue→PRへ分割。公開ネットワークと複数人認証の変更はHigh保証・独立したセキュリティレビューと人間承認を必要とする。

## 7. 根拠リンクと検証限界

- [server-init](../../lifetxt/server_init.py)、[Ubuntuガイド](ubuntu-server.md)、[Web通信保護](../ja/web-transport-security.md)、[簡易構築](../ja/distribution.md)、[通知](../ja/web.md)、[メールレポート](../en/reports.md)。
- 外部仕様: [rclone Google Drive](https://rclone.org/drive/)、[rclone S3](https://rclone.org/s3/)、[rclone crypt](https://rclone.org/crypt/)、[AWS S3保護](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html)、[Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)、[ACME DNS-01](https://letsencrypt.org/docs/challenge-types/)。

これは静的契約の調査結果であり、Google Drive/S3実送信、SMTPメール受信、私用ICS URL、VPN各種、公開HTTPS、複数人の復元・監査の**実機テストは未実施**。選択肢の自動生成実装はまだ行っていない。
