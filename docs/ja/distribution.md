# lifetxt の distribution channel

このドキュメントは [#567](https://github.com/Eruhitsuji/lifetxt/issues/567) の
canonical distribution architecture を記録します：1 つの release tag/version
から、少数の canonical artifact（Python wheel/sdist、OCI image、standalone
platform binary）を build し、それぞれの audience に適した package manager を
通じて配布します。package manager 側の metadata（winget、Homebrew、
conda-forge）は、canonical artifact への薄い adapter に留め、独立した build を
二重に持たないようにします。

```text
                         lifetxt source
                               |
                         version / tag
                               |
              +----------------+----------------+
              |                                 |
       Python artifacts                    Native artifacts
       wheel / sdist                  Win / Linux / macOS
              |                                 |
            PyPI                         GitHub Release
              |                                 |
       pip / uv / pipx          winget / Scoop / Homebrew
              |
         conda-forge

                     OCI container image
                              |
                             GHCR
                              |
                     Docker / Compose
```

各 channel は、ある version について同じ source revision を指します：Git tag、
`pyproject.toml` の `project.version`、そして公開される各 artifact 自身が持つ
version が一致しなければなりません。`scripts/check_release_tag_version.py` が
tag/version の整合性を release workflow の中で強制します。

## 1. PyPI（Python package）

[#568](https://github.com/Eruhitsuji/lifetxt/issues/568) に対応します。

### end-user 向け install

```sh
pip install lifetxt
uv tool install lifetxt
pipx install lifetxt
uvx lifetxt --help

# optional extras
pip install "lifetxt[web]"
pip install "lifetxt[tui]"
```

公開後は `lifetxt --version` が install された release version を報告します。

### Ubuntu でローカルサーバーを始める

Web UI を開く Ubuntu/Linux PC で実行します。Python 3.10 以降と
`venv`（Ubuntu の `python3-venv` パッケージ）、systemd のユーザーセッションが
必要です。lifetxt のソースフォルダーで、次のコマンドを実行します。

```sh
python3 scripts/local_server.py
```

専用の Python 環境へ Web 対応の lifetxt をインストールし、空の作業領域を作成して
ユーザーサービスを起動します。表示された URL（初期値は
[http://127.0.0.1:8000/](http://127.0.0.1:8000/)）を開き、最初のタスクを登録します。
ユーザーサービスはログイン時にも起動します。同じ PC でローカルポートに
アクセスできる利用者は Web UI を使えるため、自分が管理する PC で使用してください。

保存先の初期値は `~/.local/share/lifetxt/local-server/` です。
セットアップを再実行しても既存のデータを保持します。初回にポート 8000 が
使用中の場合は `python3 scripts/local_server.py --port 8081` を実行してください。
その後セットアップを再実行するときも同じポートを指定します。
ソースフォルダーが手元にない場合は、GitHub から
[`local_server.py`](../../scripts/local_server.py) を保存し、
保存先で `python3 local_server.py` を実行できます。

| やりたいこと | ソースフォルダーで実行するコマンド |
| --- | --- |
| 稼働状態を見る | `python3 scripts/local_server.py status` |
| 起動エラーなどのログを見る | `python3 scripts/local_server.py logs` |
| 停止・再開する | `python3 scripts/local_server.py stop` または `python3 scripts/local_server.py start` |
| 再起動する | `python3 scripts/local_server.py restart` |
| バックアップを取る | `python3 scripts/local_server.py backup` |
| ログイン時の自動起動を解除する | `systemctl --user disable --now lifetxt-local.service` |

バックアップは通常 `~/.local/share/lifetxt/local-server-backups/` の下に
毎回新規フォルダーを作って保存します。サービスの稼働中に実行すると、
コピー中だけ停止し、終了後に再開します。`XDG_DATA_HOME` を設定した場合は、
データとバックアップの両方がその配下に置かれます。別の端末から接続する場合や、
ログインとは独立して稼働させる場合は
[Ubuntu Server の構築・運用ガイド](../deployment/ubuntu-server.md)を使ってください。

作業領域とバックアップ先は、実行ユーザーが所有する非公開ディレクトリを
使用します。共有設定を検出した場合は、共有の目的を確認してから表示された
対処を実施してください。機密データとバックアップには、別途 OS や
ストレージの暗号化を使います。
[保存時の保護と運用手順](at-rest-confidentiality.md)、
[AWS EC2 での標準構築手順](../deployment/aws-ec2.md)も参照できます。

### release が PyPI に届くまで

[承認付き公開手順](release-publication.md)を使います。
`release-preflight.yml` がwheel/sdistを一度だけbuild・検証し、
`main` の手動 `release.yml` がpypi environmentのrun固有の人間承認後に
同じbytesを公開します。tag pushは公開を開始しません。
Trusted Publisherの直接jobはrelease.yml / environment pypiのままです。

### PyPI 側の一回限りの設定（maintainer 自身の作業。ここからは自動化できません）

公開が成功するには、事前に PyPI 側で Trusted Publishing を紐付ける必要が
あります。これは `lifetxt` PyPI project の owner 自身の PyPI account が必要な
ため、この repository の中や AI agent からは実行できません：

1. PyPI 上で `lifetxt` の project name を確保する（初回 publish は手動での
   `twine upload` か、project が存在する前に Trusted Publisher を登録できる
   PyPI の「pending publisher」flow のいずれかが必要です。最新の手順は PyPI
   自身の文書を参照してください）。
2. <https://pypi.org/manage/project/lifetxt/settings/publishing/> で GitHub
   Trusted Publisher を追加する：
   - Owner: `Eruhitsuji`
   - Repository: `lifetxt`
   - Workflow: `release.yml`
   - Environment: `pypi`
3. GitHubの `pypi` environmentにrequired reviewer `Eruhitsuji` と
   deployment branch `main` を設定します。prepare summaryのplan/run/attempt
   commentを承認時に入力します。実承認履歴がなければ公開前に停止します。
   PyPI側のworkflow/environment identityは維持してください。

PyPI OIDCやHomebrew権限で失敗する時、他primaryは既に公開済みの場合があります。
そのbytesを保持し、[復旧手順](release-publication.md#失敗時の復旧)に従います。

### 公開後の検証

```sh
python -m venv /tmp/lifetxt-pypi-smoke
/tmp/lifetxt-pypi-smoke/bin/pip install lifetxt
/tmp/lifetxt-pypi-smoke/bin/lifetxt --version
/tmp/lifetxt-pypi-smoke/bin/lifetxt check examples/minimal_life.txt

uv tool install lifetxt && lifetxt --version
pipx install lifetxt && lifetxt --version
uvx lifetxt --help
```

## 2. GHCR（OCI container image）

[#569](https://github.com/Eruhitsuji/lifetxt/issues/569) に対応します。

Docker は主に Web/MCP/server/NAS/VPS/home-server/CI 向けの install channel
であり、上記の通常の local CLI install を置き換えるものではありません。

### image の契約

- `ENTRYPOINT ["lifetxt"]`、`CMD` の default は `--help` のみ — image は CLI
  binary そのものとして振る舞います：`docker run ghcr.io/eruhitsuji/lifetxt:<version> check life.txt`
  は `lifetxt check life.txt` と同じことをします。
- non-root user（uid 1000）で動作し、`/data` を working directory かつ
  volume として宣言します。`life.txt`/configuration はここに mount して
  ください。
- `[web]` extra を install 済みで build されているため、同じ image で別
  build なしに Web API/UI を serve できます。
- 対応 architecture：`linux/amd64` と `linux/arm64`。
- development file・build tooling・`.git`・mutable な local state は一切
  含まれません（wheel を build する stage と、その wheel だけを新しい
  runtime layer に install する stage の 2 段階 build）。

### tag

| tag | 意味 |
| --- | --- |
| `ghcr.io/eruhitsuji/lifetxt:<version>`（例：`1.0.0`） | immutable。Git tag/GitHub Release/PyPI release と完全に一致します。production ではこちらを推奨します。 |
| `ghcr.io/eruhitsuji/lifetxt:<major>.<minor>` | convenience tag。その line の最新 patch release を指します。 |
| `ghcr.io/eruhitsuji/lifetxt:<major>` | convenience tag。その major line の最新 release を指します。 |
| `ghcr.io/eruhitsuji/lifetxt:latest` | convenience tag。最新の stable（prerelease でない）release を指します。prerelease tag（`rc`/`a`/`b` suffix）では publish されません。 |

production では immutable な version tag を pin し、convenience tag は
意図的に自動 upgrade を望む場合にのみ使ってください。

### CLI mode

```sh
docker pull ghcr.io/eruhitsuji/lifetxt:<version>

docker run --rm \
  -v "$PWD:/data" \
  ghcr.io/eruhitsuji/lifetxt:<version> \
  check /data/life.txt
```

### Web mode

```sh
docker run --rm \
  -p 8000:8000 \
  -v "$PWD:/data" \
  ghcr.io/eruhitsuji/lifetxt:<version> \
  serve /data/life.txt --host 0.0.0.0 --port 8000 --token-env LIFETXT_API_TOKEN \
  -e LIFETXT_API_TOKEN=change-me
```

（`-e LIFETXT_API_TOKEN=...` は他の `docker run` flag と同様、image name
より前に置いてください。上では可読性のため最後に示しています。）

### MCP mode

MCP は stdio protocol です。MCP client が process を spawn し、その
stdin/stdout と直接やり取りするため、detached かつ network 経由の
`docker compose up -d` service には合いません。代わりに attach した状態で
実行してください：

```sh
docker run -i --rm -v "$PWD:/data" ghcr.io/eruhitsuji/lifetxt:<version> mcp /data/life.txt
```

MCP client の `command`/`args` を、この正確な引数列で `docker` を起動する
よう設定してください（一般的な MCP client setup pattern の代わりにこれを
差し込む形になります。[ai-integration.md](./ai-integration.md) 参照）。

### Docker Compose（永続的な Web deployment）

repository root の [`docker-compose.yml`](../../docker-compose.yml) は、
そのまま copy して使える checked-in の例です：

```sh
cp docker-compose.env.example .env   # 編集して LIFETXT_API_TOKEN を設定
mkdir -p data && cp examples/minimal_life.txt data/life.txt
docker compose up -d
curl http://127.0.0.1:8000/api/health
```

default では何も pin しません（`LIFETXT_VERSION` は `latest` convenience
tag が default）。production では `.env` に `LIFETXT_VERSION=1.0.0` を
設定して immutable な release を pin してください。

### read-only と writable の使い分け

demo・閲覧専用の deployment には `serve` command に `--read-only` を追加
してください（CLI 自体の `--read-only` flag と同じで、Docker 固有のものでは
ありません）。指定しない場合、mount された `life.txt` は container の
uid-1000 user から書き込み可能です。host 側の file/directory permission が
それを許可していることを確認してください。

`--read-only` の deployment では、mounted された `/data` volume への
書き込み権限は一切不要です —— genuinely read-only な bind mount
（`docker run -v host/path:/data:ro ...`）や、host 側で別 uid が所有する
mounted directory も含みます。どちらも Linux host では現実的な
deployment 形態です。以前は必ずしもそうではありませんでした：lifetxt は
default で、serve している `life.txt` の隣に小さな internal な
revision-telemetry file を書き込みます（`--read-only` の API 契約とは
無関係です）。これが原因で、上記どちらの形態に対しても container が
即座に crash していましたが、この file を container 自身の home
directory（`LIFETXT_REVISION_METRICS_PATH`）へ ルーティングすることで
解決しました —— この image 自体の最初の実際の CI 検証で発見・修正し、
`-v ...:/data:ro` での失敗を正確に再現する regression test を追加して
います。

### update / pin の指針

- immutable な version tag は publish 後変わりません — 無期限に pin して
  安全です。
- リリースワークフローは全受入ゲートの通過後に `latest`、`<major>`、
  `<major>.<minor>` を更新します。新しいイメージを使うには、`docker pull`
  または `docker compose pull` で再取得し、コンテナを作り直します。

### image が GHCR に届くまで

読み取り専用のnative OCI producerが一度だけbuildし、実graphをsmokeして
2 platformのindexをpreflightで確定します。人間承認後、release.ymlが同じ
blobs/indexをdigest保持でversion/v-versionへ転送します。
latest/major/minorは全受入ゲート後に更新します。旧docker-publish.ymlは廃止です。

## 3. Standalone CLI binary

[#570](https://github.com/Eruhitsuji/lifetxt/issues/570) に対応します。

standalone binary は Python を一切 install せずに `lifetxt` を実行できるように
します — Python を使わない user 向けの推奨経路であり、winget/Scoop/Homebrew
（下記）が build の元にする canonical artifact でもあります。

### 対象 UX

GitHub Release から該当する artifact を download し、そのまま実行します：

```sh
lifetxt --version
lifetxt init
lifetxt doctor
lifetxt check life.txt
```

### 対応 target

| artifact | platform |
| --- | --- |
| `lifetxt-windows-x86_64.exe` | Windows x86_64 |
| `lifetxt-linux-x86_64` | Linux x86_64 |
| `lifetxt-linux-arm64` | Linux arm64 |
| `lifetxt-macos-arm64` | macOS arm64（Apple Silicon） |
| `lifetxt-macos-x86_64` | macOS x86_64（Intel） |

各 release では、全 artifact をカバーする `SHA256SUMS` file も同時に
公開されます。

### bundling の方式

[PyInstaller](https://pyinstaller.org/) を
[`packaging/pyinstaller/lifetxt.spec`](../../packaging/pyinstaller/lifetxt.spec)
経由で使い、platform ごとに 1 つの `--onefile` executable を作ります
（PyInstaller は各 target platform 上で native に実行する必要があるため、
`.github/workflows/release-preflight-standalone.yml` は 1 つの host から
cross-compile するのではなく、対応する GitHub-hosted runner ごとに build
します）。

**部分的な複数 artifact ではなく、1 つの完全な artifact。** bundle には
core・`web`・`tui` を含みます：standalone binary からそのまま
`lifetxt serve` と `lifetxt tui` の両方が動作します。これは本 project 自身の
「canonical artifact は 1 つに」という design 原則とも一致します —
Python packaging を避けるために standalone binary を選んだ user に、
「CLI のみ」と「full」のどちらを download するか選ばせるべきではありません。

frozen された binary には次が含まれます：

- lifetxt 自身の package data（分割された Web UI の HTML/CSS/JS resource）。
- `uvicorn` が実行時に文字列で動的 import する protocol/loop/lifespan の
  submodule（これらは PyInstaller の静的 import 解析だけでは検出できない
  ため、spec で明示的に collect しています）。
- `tzdata`（Windows build のみ）。`pyproject.toml` 自体の platform marker
  付き runtime dependency と同じ理由です（Windows には `zoneinfo` が読める
  IANA timezone database が存在しないため。背景となった incident は
  [RULES.md の Runtime Dependencies section](../../.ai/project/RULES.md#runtime-dependencies)
  を参照してください）。

### local での build

```sh
pip install ".[web,tui]" pyinstaller
pyinstaller packaging/pyinstaller/lifetxt.spec --distpath dist/standalone --clean --noconfirm
dist/standalone/lifetxt --version   # Windows では dist/standalone/lifetxt.exe
```

### 実施した検証

`standalone-binaries.yml` の matrix にある各 target は、それぞれの native
runner 上で以下を実行します：`--version`、実 example に対する `check`、
clean な scratch directory での `init`/`doctor`、空白と非 ASCII 文字を含む
directory path 内での `init`/`check`、そして `#!timezone: Asia/Tokyo` の
fixture に対する `check`/`today` の組み合わせによる timezone 解決の確認。
この project 自身の local Windows build ではさらに、`serve` mode が
`/api/health` に応答し、frozen された binary から bundle された Web UI の
HTML を serve できることも確認しています。

### 既知の制限（最初の slice）

- **code signing / notarization は未実装です。** 未署名の Windows binary
  は SmartScreen 警告を発生させ、未署名・未 notarize の macOS binary は
  明示的な user override（右クリック→開く、または
  `xattr -d com.apple.quarantine`）なしでは Gatekeeper にブロックされます。
  最初の slice では signing を blocker ではなく関連する follow-up として
  扱うという issue 自体の指針に従い、follow-up として明示的に記録します。
- **起動時間と binary size は最適化していません。** `--onefile` build は
  実行のたびに一時 directory へ self-extract するため、`--onedir` 構成より
  遅くなります。1 つの download 可能な file であるという単純さと引き換えに
  数百 ms の起動遅延を許容しています。これは issue 自体の「size の最小化
  より信頼できる動作を優先する」という指針と一致します。
- **UPX 圧縮は無効化しています**（spec の `upx=False`）。UPX で圧縮された
  executable は、非圧縮のものより antivirus の heuristic に引っかかることが
  多いためです。artifact size が実際に問題になった場合は見直す余地が
  あります。

### 下流での利用

これらの binary は、winget（#571）・Homebrew Tap（#572）・standalone な
Tauri desktop bundle（#574）が build の元にする canonical artifact です。
本 document 冒頭の distribution architecture を参照してください。

## 4. winget と Scoop（Windows package manager）

[#571](https://github.com/Eruhitsuji/lifetxt/issues/571) に対応します。
どちらも #570 の standalone Windows binary への薄い adapter であり、
別の build を導入するものではありません。

### winget（主経路）

```powershell
winget install Eruhitsuji.lifetxt
```

winget は現行の Windows に標準搭載されており別途 install が不要なため、
主経路として推奨します。package は `InstallerType: portable`（silent
install switch を持つ `setup.exe` ではなく、そのままの standalone
executable）を使います。winget は manifest の `Commands` field に宣言した
`lifetxt` という command name で、download した binary を PATH へ symlink
します。

**この repository は `microsoft/winget-pkgs` へ自動 submit しません。**
`scripts/generate_winget_manifest.py` は 1 つの release に対して必要な 3 つの
manifest file（version・installer・default-locale。manifest schema
1.6.0）を生成し、`release.yml` がcanonical primary検証後に生成し、手動提出用artifactとして保存します。submit 自体は release ごとに手動で
行う 1 回限りの step です：

```sh
# local で、あるrelease の published SHA256SUMS から：
python scripts/generate_winget_manifest.py \
  --version 1.0.0 \
  --installer-url https://github.com/Eruhitsuji/lifetxt/releases/download/v1.0.0/lifetxt-windows-x86_64.exe \
  --sha256 <その release の SHA256SUMS にある sha256>

# または Microsoft 自身の submission tool を同じ release asset に対して使う：
winget install wingetcreate
wingetcreate submit --token <public_repo scope を持つ GitHub token> \
  packaging/winget/generated/Eruhitsuji/lifetxt/1.0.0/
```

`wingetcreate submit` はあなた自身の GitHub identity で
`microsoft/winget-pkgs` へ PR を開きます。あなたの credential なしに
non-interactive に行う方法はなく、これはこの issue で設定した境界と
一致します。

submission が受理された後（winget-pkgs 自体の CI が manifest を検証し、
moderator が merge します。通常数日以内）：

```powershell
winget install Eruhitsuji.lifetxt
winget upgrade Eruhitsuji.lifetxt
winget uninstall Eruhitsuji.lifetxt
lifetxt --version
```

winget は新しい shell の PATH を自動更新します。すでに開いている
terminal では、初回 install を反映するために再起動が必要です。

### Scoop（副経路）

```powershell
scoop bucket add <bucket-name> <bucket-url>   # tap/bucket が公開された後
scoop install lifetxt
```

`scripts/generate_scoop_manifest.py` が同様に `lifetxt.json` を生成し、
こちらも `release.yml` の下流stage によって自動生成されます。Scoop の
manifest は「bucket」repository（`.json` file だけの普通の Git repo）に
置かれます。この project はまだ自前の bucket を持っておらず、これは
issue 自体の「Scoop は副経路」という scope guidance と一致します —
生成された manifest は、project 所有の bucket（作成され次第）か、
[`ScoopInstaller/Extras`](https://github.com/ScoopInstaller/Extras) の
ような community bucket への submission、いずれにもそのまま publish
できる状態です。どちらも、この repository が自動では行わない外部の
human identity による操作です。

```powershell
scoop install ./packaging/scoop/generated/lifetxt.json   # local file。manifest 自体の動作確認用
lifetxt --version
scoop uninstall lifetxt
```

## 5. Homebrew Tap

[#572](https://github.com/Eruhitsuji/lifetxt/issues/572) に対応します。

```sh
brew install Eruhitsuji/tap/lifetxt
```

### winget/conda-forge と異なり自動 publish される理由

winget と conda-forge は、この project が所有していない repository
（`microsoft/winget-pkgs`、`conda-forge/staged-recipes`）への PR が必要な
ため、submit は意図的に手動の human identity による操作としています
（section 4・6 参照）。Homebrew Tap は違います：
`brew install Eruhitsuji/tap/lifetxt` は
[`Eruhitsuji/homebrew-tap`](https://github.com/Eruhitsuji/homebrew-tap) ——
この project の maintainer 自身が所有する repository —— に対して動作しま
す。自分自身の release workflow から自分自身の repository へ publish する
ことは、他人の repository へ PR を開くこととは種類が異なる操作であるため、
`release.yml` は全primary/canonical検証後にFormulaを更新し、remoteを読み戻します。
Homebrew失敗時はLatestを停止します。

### Formula の設計

`Formula/lifetxt.rb`（
[`scripts/generate_homebrew_formula.py`](../../scripts/generate_homebrew_formula.py)
が生成）は薄い adapter です：実行中の platform（macOS arm64/x86_64、
Linux arm64/x86_64）に対応する #570 の standalone binary を download し、
そのまま install します —— source からの build も、application logic の
重複もありません。これは issue 自体が挙げている「#570 の canonical で
immutable な release artifact を消費することを優先する」選択肢であり、
Python package ベースの Formula ではありません。

### 一回限りの設定（maintainer 自身の作業）

workflow 実行が受け取る default の `GITHUB_TOKEN` は、それが実行される
repository にしか scope されないため、*別の* repository
（`Eruhitsuji/homebrew-tap`）へ push するには、その repository への
access 権を持つ token が必要です：

1. [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new)
   を、`Eruhitsuji/homebrew-tap` repository のみを対象に、**Contents:
   Read and write** 権限で作成する。
2. それを `Eruhitsuji/lifetxt` の repository secret として
   `HOMEBREW_TAP_TOKEN` という名前で追加する（Settings → Secrets and
   variables → Actions）。

Homebrew credential不足・権限エラー時はそのchannelとLatestを停止します。
既に公開したprimaryは保持し、同じ元preflightで新しい承認runから再開します。

### install 済み Formula の検証

```sh
brew install Eruhitsuji/tap/lifetxt
lifetxt --version
brew upgrade lifetxt
brew uninstall lifetxt
```

### Homebrew Core

最初の slice では追求しません。issue 自体の指針と一致します —— Homebrew
Core にはこの project の release cadence とは独立した独自の
acceptance/notability 要件があります。将来 Core への適格性を見直す issue
が立たない限り、Tap が引き続きサポートされる経路です。

## 6. conda-forge

[#573](https://github.com/Eruhitsuji/lifetxt/issues/573) に対応します。
まず実際の PyPI release が存在する必要があります（section 1）——
issue 自体の scope guidance に従い、recipe は独立した第二の release
origin になるのではなく、PyPI の sdist から build します。

```sh
conda install -c conda-forge lifetxt
```

### recipe の設計

`meta.yaml`（
[`scripts/generate_conda_recipe.py`](../../scripts/generate_conda_recipe.py)
が生成）は `noarch: python` です —— lifetxt の core には compiled
extension も、Windows のみの `tzdata` を除く third-party runtime
dependency もありません（conda の `# [win]` selector で宣言しており、
`pyproject.toml` 自体の `sys_platform == 'win32'` marker と対応します）。
公開された PyPI sdist から `pip install . --no-deps` で install します
（vendored な build step も packaging logic の重複もありません）。
install 後に `lifetxt --version` と `lifetxt check --help` を test します。

### この repository は conda-forge へ自動 submit しません

`conda-forge/staged-recipes` は community 運営の repository です。そこへ
recipe を submit することは、あなた自身の GitHub identity での PR に
なり、winget（section 4）で設定した境界と一致します。
`release.yml` は全primaryとPyPI sdistの実download/hash確認後に `meta.yaml` を自動生成し、download 可能な workflow
artifact として upload します。submit 自体は手動 step です：

```sh
# 実際の PyPI release が存在した後、その public な sdist から：
python scripts/generate_conda_recipe.py \
  --version 1.0.0 \
  --sha256 <lifetxt-1.0.0.tar.gz の sha256。例えば `pip download --no-deps --no-binary :all:` や release 自体の SHA256SUMS から>

# conda-forge/staged-recipes を fork し：
mkdir -p recipes/lifetxt
cp packaging/conda-forge/generated/recipe/meta.yaml recipes/lifetxt/
# commit・push し、conda-forge/staged-recipes へ PR を開く
```

conda-forge 自身の CI（`linter`・`build`）が PR 上で recipe を検証します。
merge されると、conda-forge の bot が `lifetxt-feedstock` repository を
作成・維持し、以降の version bump の多くを自動的に扱います
（conda-forge maintainer —— つまりあなた —— は、それでも各 bump PR を
review・merge します。この継続的な workflow は feedstock repository 側
で行われるものであり、ここでの話ではありません。詳細は conda-forge 自身
の [maintainer documentation](https://conda-forge.org/docs/maintainer/updating_pkgs.html)
を参照してください）。

### install 済み package の検証

```sh
conda create -n lifetxt-smoke -c conda-forge lifetxt
conda run -n lifetxt-smoke lifetxt --version
conda run -n lifetxt-smoke lifetxt check examples/minimal_life.txt
```

### scope

最初の submission では core package のみを対象とします。issue 自体の
「conda の optional feature/extras 方針を確認する。core package support
が最低要件」という guidance と一致します —— `web`/`tui` extra は最初の
conda-forge recipe には含まれません。将来の recipe 改訂（あるいは別の
`lifetxt-web`/`lifetxt-tui` output）は候補となる follow-up であり、この
slice には含まれません。

## 7. standalone な lifetxt Desktop

[#574](https://github.com/Eruhitsuji/lifetxt/issues/574) に対応します。

### desktop app の対象 UX

```text
installer を download -> lifetxt Desktop を install -> 起動 -> app が表示される
```

事前の Python・pip・uv・Rust・lifetxt CLI の install は不要です。

ネイティブの **Desktop** メニューから、**Always on Top** でウィンドウを
常に手前に表示できます。**Startup Page (Next Launch)** では、次回の
ローカルと保存済みリモート接続で開く画面を Home・Desk・Planner・Capture から選べます。
設定は端末ごとに保存され、`--server-url` で起動した場合は指定した URL を開きます。

トレイまたは Desktop メニューの **入力画面を開く** でメインウィンドウの Capture を開けます。

メインウィンドウを閉じると、分かりやすい確認ダイアログで、トレイ常駐・完全終了・キャンセルを選べます。
常駐の選択肢は、常駐設定が有効で通知領域を利用できる場合に表示されます。
トレイの **lifetxt を終了** でも確認します。
Windows では通知領域の隠れたアイコンも確認してください。設定の
**通知領域を再確認** で利用状態を更新できます。Linux では
StatusNotifierHost 対応のパネルが必要です。

トレイまたは Desktop メニューの **クイック追加** は別の Capture
ウィンドウを開きます。**キオスク表示** は現在の接続先の Web キオスクを
最大化して表示します。専用ウィンドウを閉じると表示を終了できます。
手前への固定は **常に手前に表示** で切り替えられます。既定は無効です。

**Desktop → Settings** から、常駐・ログイン時の起動・デスクトップ通知・接続先を
設定できます。**Updates → Check for updates** では、インストール済みの版と
最新の公式リリースを比較できます。**Open official downloads** から OS に
合う配布物を選んでください。設定はインストール先と別の場所に保存されます。

**デスクトップ → 通知設定…** で **デスクトップの自動通知を有効にする** を
オンにして保存します。**テスト通知を送信** で OS への配信、**通知 API への接続を確認**
でサーバーへの接続を確認できます。接続・再接続・起動時接続・`--server-url` では、接続前に
`/api/health` を確認し、lifetxt サーバーと確認できた場合だけ開きます。
`/life/` などの配備パスも維持します。
**通知一覧を開く** と現在の接続先の一覧が開きます。
内蔵サーバーと設定済みの LAN サーバーに対応し、トレイ常駐中も確認を続けます。
接続先はサーバー側で Web 通知が有効で、WebView のログイン Cookie を使わずに
通知 API を読み取れる必要があります。HTTPS には OS が信頼する証明書を使用します。

Windows では **閉じたときにトレイに常駐** を有効にすると、メインウィンドウを
閉じたあとも通知を受信できます。自動通知が届くと lifetxt のトレイアイコンに
新着マークが付きます。右クリックして **通知一覧を開く** を選ぶと、
現在の接続先の一覧が開きます。Windows の通知センターは Windows 11 では
**Win+N**、Windows 10 では **Win+A** で開けます。

### 構成：引き続き companion process、bundle された runtime を追加

lifetxt Desktop（[`desktop/`](../../desktop/)、issue #233 の元の design）は、
`lifetxt serve` を child process として spawn し、結果の Web UI を表示する
薄い Tauri window です —— 自身の life.txt logic を持ったことは一度もなく、
本 #574 もそれを変更しません。変わるのは *どの* `lifetxt` を spawn するかです：
app 自身の installer は、section 3 の standalone binary をそのまま自身の
resource directory 配下に bundle するようになり、shell は `PATH` 上の何かより
その bundle された copy を優先します：

```text
backend の解決順序：
  1. <app resource dir>/bin/lifetxt(.exe)   <- この app 自身の installer が bundle（#574）
  2. lifetxt                                 <- PATH。#233 から変更なし
  3. python -m lifetxt                       <- PATH。#233 から変更なし
  4. python3 -m lifetxt                      <- PATH。#233 から変更なし
  5. py -m lifetxt                           <- PATH。#233 から変更なし
```

source build（`resources/bin/` に何も copy していない状態での
`cargo build`/`cargo run`）は bundle された candidate を見つけられず、
そのまま手順 2 へ通過します —— #574 以前の開発者向け workflow は変わりません。
Rust/Tauri 側に lifetxt の application logic は再実装されておらず、bundle
された artifact は section 3 と *同じ* PyInstaller binary であり、第二の
build ではありません。

### installer の build

```sh
pip install ".[web,tui]" pyinstaller
python packaging/tauri-desktop/prepare_bundled_runtime.py   # #570 の binary を build し resources/bin/ へ配置
python scripts/set_tauri_desktop_version.py --version 1.0.0  # installer 自身の version を release と一致させる
cargo install tauri-cli --version "^2" --locked
cd desktop/src-tauri && cargo tauri build
```

読み取り専用の `release-preflight-desktop.yml` がnative installerをbuild・検証します。
承認後、release.ymlが同じbytesを公開し、全installerを単一canonical inventoryへ含めます。

### version の traceability

installer 自身の version（`tauri.conf.json`）は、各 release で bundle される
lifetxt runtime と全く同じ version に設定されます ——
`scripts/set_tauri_desktop_version.py` が両者を 1:1 で結び付け、desktop
shell を独立した version 体系にはしていません。これは issue 自体の
「Desktop と bundle された runtime の version が再現可能で、immutable な
lifetxt release と紐付いている」という要件を、正しさを保ったまま最も単純な
形で満たします。

### data の保存

issue #233 から変更ありません：`life.txt` と configuration は引き続き完全に
外部の、user 所有の file のままです —— app には application 固有の
database がなく、何も自身の内部に閉じ込めません。この slice では、Tauri
shell 自体に初回起動時の file picker・「life.txt を作成/開く」UI は
追加していません（その flow はすでに served される Web UI 側にあり、この
shell はそれをそのまま表示します）。native な同等機能の追加は、暗黙に
欠落しているのではなく、明示的な未実装の follow-up として扱います。

### error の可視化

bundle された runtime・PATH 上の runtime のいずれも見つからない場合、または
見つかった runtime が 15 秒以内に健全にならない場合、window は何を試したか
（bundle された runtime、その後 PATH の候補）を平易な言葉で説明し、空白や
frozen のまま止まることはありません。存在はするが動作しない bundle
（壊れた install、あるいは architecture の不一致）は、そのまま失敗させる
のではなく PATH での discovery へ通過します。そのため、壊れた bundle が
別途 lifetxt を install 済みの user を必ずしも詰ませることにはなりません。

### bundle された runtime について実施した検証

この project 自身の Windows sandbox で：section 3 の standalone binary を
build し、source の `cargo run` がその解決された（dev mode の）resource
path に何も見つけられず正しく PATH へ通過することを確認（#233 の元の
挙動が影響を受けていないことの証明）した上で、Tauri の installer bundler
が実際の install で配置する内容を再現するため、同じ解決済み location へ
binary を配置し、app を起動して、実際の Windows process tree から
`lifetxt_desktop.exe` が child process として
`resources\bin\lifetxt.exe serve --host 127.0.0.1 --port <port>` を
正確に spawn したことを確認しました。実際の installer を生成する完全な
`cargo tauri build` は、この sandbox では完了していません ——
`tauri-cli` の install が、この変更とは無関係な、この sandbox 固有の
既存 toolchain 競合に当たったためです（正確な失敗内容と、GitHub の
clean な runner 上の CI には影響しないと考えられる理由については
[`desktop/README.md`](../../desktop/README.md#verification-performed-for-the-bundled-runtime-path-574)
を参照してください）。これは検証済みと主張せず、未検証の gap として
正直に記録します。

### desktop installer の既知の制限

- Desktop の release preflight は自己署名を使用します。信頼された署名と
  macOS 公証は未対応です。[自己署名ガイド](desktop-signing.md)を参照してください。
  standalone binary には section 3 の制限が残ります。
- macOS/Linux の desktop installer build は CI 上に組み込まれていますが、
  この project 自身の（Windows のみの）開発 sandbox では検証していません。
- 署名付きの自動更新と、上書きインストールの実機検証は改善計画（#2005）で追跡します。

### contributor 向け install と end-user 向け install の違い

lifetxt 自体の source を変更する contributor は、引き続き editable install
（`pip install -e ".[dev]"`。
[Development environment](../../readme.md#development-environment) 参照）を
使います。`lifetxt update`/`lifetxt server-update` は、checkout を
fast-forward するためにこの editable な git-backed install に依存します。
`pip install lifetxt`（本ドキュメント）は別の、通常の end-user 向け経路で、
git checkout の存在を前提としません。

## リリース番号とサブバージョン

通常の正式版は `vX.Y.Z` とし、必要な補正のみ `vX.Y.Z.N` を使用します。
省略した `N` は0で、`v1.0.4` と `v1.0.4.0` は同じ版です。同じ版を別タグで
重複公開せず、通常表記は3区切りを維持します。大小は4要素の数値として比較します。
例: `1.0.4 = 1.0.4.0 < 1.0.4.1 < 1.0.4.2 < 1.0.4.10 < 1.0.5`。

| 対象 | 通常版の例 | サブバージョンの例 |
| --- | --- | --- |
| Core、Mini CLI、Git tag、PyPI、配布manifest | `1.0.4` | `1.0.4.1` |
| Cargoのpackage/lock、Tauri config | `1.0.4` | `1.0.4+1` |
| GHCRの固定タグ | `1.0.4` / `v1.0.4` | `1.0.4.1` / `v1.0.4.1` |

`+N` はSemVer必須メタデータへの変換です。SemVerの大小比較ではbuild metadataを
無視するため、`1.0.4` と `1.0.4+1` は同順位ですが、両方とも `1.0.5` より古い版です。
lifetxtの `update-check` / `update` は元の番号を使い、サブバージョンを数値比較します。
CargoのMini crateは `publish = false` のままです。crate依存解決の順序に `+N` を使いません。

バージョン更新時は `pyproject.toml` と `lifetxt/__init__.py` に同じ元番号を設定し、
Miniの `Cargo.toml` / `Cargo.lock` には上表の変換番号を設定します。
`python scripts/check_lifetxt_mini_version.py --tag v1.0.4.1` と、ビルド後の
`--binary <Mini実行ファイル>` でCore/タグ/メタデータ/実出力を検証します。
`python scripts/set_tauri_desktop_version.py --version 1.0.4.1` はTauri向け設定を生成します。

DesktopのネイティブメタデータはOSの制約を受けます。Windows用の数値build番号は
`N` を保持します（MSIの上限65535）。macOSの標準versionフィールドは3区切りに保ち、
生成した `.release-version.plist` の `LifetxtReleaseVersion` に元番号を保存します。
`+N` やmacOS標準フィールド単独でネイティブ自動更新の順序を保証しません。
各OSへの実インストール/上書き更新はリリース時に別途確認してください。
