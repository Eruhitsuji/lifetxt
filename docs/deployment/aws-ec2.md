# AWS EC2 で lifetxt を運用する標準手順

この手順は、1人で使う Ubuntu の EC2 に lifetxt を置き、
稼働とデータ保存を AWS 上で完結させる構成です。サーバー管理は
AWS コンソールの Session Manager、Web UI は手元のブラウザーから
Session Manager のポート転送を使います。Web UI を複数端末で使う場合は
[認証付き HTTPS でのアクセス](#認証付き-https-でのアクセス)を参照してください。

## 1. EC2 とストレージを用意する

| 項目 | 設定 |
| --- | --- |
| インスタンス | Amazon EC2 の Ubuntu LTS。SSM Agent がインストールされ、起動していることを確認する。 |
| セキュリティグループ | インバウンドを空にする。SSH と lifetxt のポートは閉じる。SSM が使う AWS エンドポイントと、OS・lifetxt の取得先に到達できるアウトバウンド経路を用意する。 |
| IAM | EC2 に Systems Manager 用のインスタンスプロファイルを付ける。管理者側は対象インスタンスと利用するセッション文書に権限を絞る。 |
| データ | 暗号化した専用 EBS ボリュームをインスタンスと同じ AZ に作り、終了時に削除しない設定でアタッチする。ルートボリュームも暗号化する。 |

公式手順は [Systems Manager のインスタンス権限](https://docs.aws.amazon.com/systems-manager/latest/userguide/setup-instance-permissions.html)、
[Session Manager の前提条件](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-prerequisites.html)、
[EBS の暗号化](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-encryption.html)を参照してください。
EC2、EBS、スナップショットやネットワークの利用形態に応じて料金がかかります。

既存のインターネット向けサブネットを使う場合は、必要な外向き通信が可能か
確認します。プライベートサブネットでは、SSM とパッケージ取得先への経路を
別途用意します。どちらでもこの構成のインバウンドは空のままです。

EC2 コンソールから **接続 → Session Manager** を選び、
[専用ボリュームを利用可能にする手順](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-using-volumes.html)
に従って `/srv/lifetxt` にマウントします。初期化対象が新規の空ボリュームであることを
確認してください。永続マウントにはデバイス名の代わりに UUID を使います。
`findmnt --mountpoint /srv/lifetxt` で、専用ボリュームがマウントされたことを確認します。

## 2. lifetxt をインストールして起動する

初回セットアップ例です。例のバージョンを採用するリリースの番号に変更します。
アプリケーションと仮想環境は `/opt/lifetxt`、データは `/srv/lifetxt` に置き、
Web サービスは専用の非ログインユーザーで起動します。

```sh
sudo apt-get update
sudo apt-get install -y git python3-venv curl
sudo adduser --system --group --no-create-home --home /srv/lifetxt lifetxt
sudo install -d -m 0755 -o "$(id -un)" /opt/lifetxt

release=1.0.5.3
git clone --branch "v$release" --depth 1 https://github.com/Eruhitsuji/lifetxt.git /opt/lifetxt/src
python3 -m venv /opt/lifetxt/venv
/opt/lifetxt/venv/bin/python -m pip install "lifetxt[web]==$release"
```

次のブロックはマウントを確認し、初回データと systemd ユニットを用意します。
既存のデータを引き継ぐときは、先に[復元手順](#4-バックアップ更新復元)を使います。

```sh
(
  set -eu
  findmnt --mountpoint /srv/lifetxt
  test ! -e /etc/systemd/system/lifetxt.service
  test ! -e /etc/systemd/system/lifetxt.service.d/storage.conf
  sudo install -d -m 0700 -o lifetxt -g lifetxt /srv/lifetxt
  sudo -u lifetxt sh -c 'umask 077; set -C; : > /srv/lifetxt/life.txt; printf "{}\n" > /srv/lifetxt/.lifetxt.json'
  sudo install -m 0644 /opt/lifetxt/src/contrib/systemd/lifetxt.service /etc/systemd/system/lifetxt.service
  sudo install -d /etc/systemd/system/lifetxt.service.d
  sudo tee /etc/systemd/system/lifetxt.service.d/storage.conf >/dev/null <<'EOF_UNIT'
[Unit]
RequiresMountsFor=/srv/lifetxt
ConditionPathIsMountPoint=/srv/lifetxt

[Service]
UMask=0077
EOF_UNIT
  sudo systemctl daemon-reload
  sudo systemctl enable --now lifetxt.service
)
```

サービスは `127.0.0.1:8765` で待ち受けます。専用ボリュームがない状態で
ルートディスク上の同名フォルダーに書き込まないよう、systemd で
マウントを起動条件にしています。起動後は次を確認します。

```sh
systemctl status lifetxt.service
curl --fail http://127.0.0.1:8765/api/health
sudo journalctl -u lifetxt.service -n 50 --no-pager
```

## 3. 手元のブラウザーで開く

手元の PC に AWS CLI と Session Manager プラグインを用意します。
対象アカウント・リージョンの認証情報を使い、インスタンス ID を置き換えて
[ポート転送セッション](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html)
を開始します。コマンドは Bash の例です。

```sh
aws ssm start-session --target i-INSTANCE_ID \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["8765"],"localPortNumber":["18765"]}'
```

セッションを開いたまま、手元のブラウザーで
[http://127.0.0.1:18765/](http://127.0.0.1:18765/) を開きます。
この構成では AWS IAM が接続の入口です。同じ EC2 にシェル接続できる
利用者や、手元の転送ポートにアクセスできる利用者も Web UI に到達できるので、
個人専用の環境として使います。利用を終えたら転送セッションを閉じます。

## 4. バックアップ・更新・復元

1. **バックアップ**。AWS Backup または Data Lifecycle Manager でデータ用 EBS の
   定期スナップショットと保持期間を設定します。更新直前など整合性が必要な
   手動スナップショットでは、書き込みサービスを停止してから実行します。
   添付や他の書き込み先を別経路に置いた場合は、その保存先も対象に含めます。
   [EBS スナップショット作成手順](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-creating-snapshot.html)
2. **更新**。適用前のリリースとスナップショット ID を記録し、サービス停止中に
   同じ仮想環境へ明示したリリースをインストールします。起動後に
   `/api/health` とブラウザーで保存済みデータを確認します。Git 管理の配備では、
   [ガード付き更新手順](ubuntu-server.md#6-update-and-rollback)を利用できます。
3. **復元確認**。スナップショットから同じ AZ に別のボリュームを作り、
   別パスへマウントして `life.txt`、設定、添付を確認します。本番ボリュームの
   切替は確認を終えてから行い、切替後のヘルスチェックと Web UI まで確認します。
   ファイル単位では[復元手順](ubuntu-server.md#conservative-restore-drill)も参照できます。

## 認証付き HTTPS でのアクセス

スマートフォンなど、ポート転送を使わずに接続する端末がある場合は、
[Ubuntu Server のリバースプロキシ手順](ubuntu-server.md#4-reverse-proxy)に沿って、
TLS と認証を持つリバースプロキシを設置します。外からの接続は HTTPS の入口へ
絞り、EC2 上の lifetxt はループバックで動かし続けます。公開前に、未認証の
ブラウザーで Web UI と API の読み書きが拒否されること、および認証済みの
ブラウザーで編集できることを確認します。詳細は
[Web の通信とプロキシの保護](../en/web-transport-security.md)を参照してください。
