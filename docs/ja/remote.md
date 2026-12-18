# Remote Safe Mode

Remote Safe Modeは、life.txt workspaceを認証付きで参照するための小さなread surfaceです。既定では無効であり、authoritative fileはローカルに保持されます。authoritativeなremote mutationはまだ有効化されません。

## セキュリティモデル

`remote.enabled: true`でRemote APIを公開します。すべてのAPI requestは設定済みprincipalとして認証されます。標準roleは`owner`、`editor`、`reader`、`auditor`で、`read`、`write`、`admin`、`audit` scopeへ展開されます。scopeに加えてproject、group、owner、visibilityも検査されます。

Bearer secretは設定ファイルやclient profileへ保存しません。principalの`token_env`で環境変数名を参照します。trusted reverse proxyが`X-Lifetxt-Principal`を伝達できるのは、直接接続元が`remote.trusted_proxies`に含まれる場合だけです。forwarded protocol／host headerもtrusted peerから届いた場合だけ信頼します。

loopback以外ではHTTPSが必須です。`remote.allow_loopback_http`はローカル開発専用です。absolute local path、credentialに見えるfield、raw source text、詳細なparser diagnosticsはRemote responseから削除またはredactされます。

`remote.audit_log`はauthoritativeなlife.txt input／writable fileと同じpathにできません。同一pathの場合はRemote serverの起動を拒否します。

### Single-worker deployment

Remote Safe Modeのprincipal単位rate limitingとopaqueなbrowser sessionストアは、いずれもprocess-localなin-memory stateで、共有backendを持ちません。`lifetxt serve`自体には`--workers`optionがなく、単一processでしか起動できません。ASGI applicationを外部のmulti-worker manager（gunicorn、`uvicorn --workers N`、あるいはPaaSの既定multi-worker mode）から直接起動した場合、認証やrate limitを行ったworkerとは別のworkerがrequestを受け取ると、そのworkerは別のcounter・別のsession tableを参照することになり、login throttlingが静かに弱まり、session挙動も不整合になります。

`remote.enabled`がtrueのとき、サーバーは`WEB_CONCURRENCY`環境変数（複数のplatform・process managerがこの目的で設定するde facto標準）が`1`を超えて検出された場合、起動を拒否します。この検出はbest-effortであり、すべてのmulti-worker deployment構成を網羅するものではなく、検出されないことがsingle-worker deploymentの保証にはなりません。`remote.allow_multi_worker: true`を設定すると、worker間でのthrottling・session整合性の低下を許容した上でそのまま起動します。

## Protocol negotiation

version headerを送らない既存clientには、互換性のためRemote protocol version 1を使用します。新しいclientはversion 2を要求してください。

```http
X-Lifetxt-Remote-Version: 2
```

すべてのAPI responseには次のheaderが付与されます。

```text
X-Lifetxt-Remote-Version
X-Lifetxt-Remote-Min-Version
X-Lifetxt-Remote-Capability-Revision
X-Request-ID
```

未対応versionは`REMOTE_VERSION_UNSUPPORTED`、HTTP 426で拒否されます。version 2ではbrowser session、CSRF／Origin検証、resource catalog、aggregate diagnostics、capability revision negotiation、`workspace-sync-snapshot` featureを利用できます。

## 設定例

```json
{
  "remote": {
    "enabled": true,
    "browser_ui": true,
    "allow_loopback_http": false,
    "rate_limit_per_minute": 120,
    "browser_login_rate_limit_per_minute": 10,
    "browser_session_ttl_seconds": 28800,
    "browser_session_idle_seconds": 1800,
    "browser_session_max": 256,
    "session_cookie_name": "lifetxt_remote_session",
    "csrf_header": "X-CSRF-Token",
    "allowed_origins": ["https://life.example.test"],
    "audit_log": ".cache/lifetxt/remote-audit.jsonl",
    "audit_max_bytes": 5242880,
    "principals": [
      {
        "id": "alice",
        "role": "editor",
        "token_env": "LIFETXT_REMOTE_ALICE_TOKEN",
        "projects": ["web"],
        "groups": ["engineering"],
        "visibilities": ["public", "shared", "team"]
      }
    ],
    "trusted_proxies": ["10.0.0.0/8"]
  }
}
```

secretは設定ファイルの外で指定します。

```console
export LIFETXT_REMOTE_ALICE_TOKEN='replace-with-a-random-secret'
```

`allowed_origins`にはpathを含まないHTTP(S) originだけを指定できます。cookie名とCSRF header名は有効なHTTP tokenである必要があり、不正なsession設定はserver起動時に拒否されます。

## Browser session

`remote.browser_ui`を有効化して`/remote`を開きます。browserはBearer tokenを一度だけ送信し、opaqueなserver-side sessionへ交換します。login後にtoken inputは消去され、local storage、session storage、cookie、profile、response、audit detailへ保存されません。

session cookieの性質は次のとおりです。

- opaqueかつserver-side管理
- `HttpOnly`
- `SameSite=Strict`
- 明示したloopback開発例外を除いて`Secure`
- pathは`/api/remote/`に限定
- logout、principal削除／無効化、expiry、eviction、server restartで無効化

browser-sessionによるunsafe requestには、設定済みCSRF headerと完全一致する許可済み`Origin`の両方が必要です。loginにもexact Originが必要で、通常requestとは別のlogin rate limitが適用されます。再login時はcookieをrotationし、旧sessionをrevokeします。

Browser session endpointはprotocol version 2専用です。

```text
POST /api/remote/v1/browser/login
GET  /api/remote/v1/browser/session
POST /api/remote/v1/browser/logout
```

## HTTP read surface

互換route:

```text
GET  /api/remote/v1/capabilities
GET  /api/remote/v1/session
GET  /api/remote/v1/snapshot
GET  /api/remote/v1/tickets
GET  /api/remote/v1/projects
GET  /api/remote/v1/audit
POST /api/remote/v1/write-check
```

protocol version 2 route:

```text
GET /api/remote/v1/resources
GET /api/remote/v1/resources/{resource}
GET /api/remote/v1/diagnostics
```

### Workspace sync snapshot

protocol version 2の`GET /api/remote/v1/snapshot`は、server-authoritativeな
multi-device accessのread基盤です。従来のticket／project fieldに加えて次を返します。

- 後続のguarded mutationが指定するworkspace全体のaggregate `revision`
- 認証済みprincipalの通常のaccess grantでfilter済みの`items`
- opaqueな`workspace.workspace_id`と、順序付きのopaque source ID
- 各sourceのrole、既定visibility、存在状態、設定済みwrite targetかどうか
- source text、item ID、filesystem pathを含まないaggregate diagnostic count

opaque IDはprotocol identityでありserver pathではありません。generated、archive、
readonly、reference sourceはwritableとして公開されません。responseには設定secret、
token／session／audit／backup state、raw source text、attachment byteを含めません。
snapshot構築中にsourceが変化した場合、serverは
`REMOTE_SNAPSHOT_REVISION_CHANGED`（HTTP 409）を返します。clientは異なるrevisionの
状態を混在させず、requestを再実行する必要があります。

protocol version 1は従来のsnapshot shapeを維持します。このsnapshotはread contract
であり、offline write、local file replication、自動conflict resolutionを有効化しません。

### Authoritative item mutation

`remote.item_writes_enabled: true`でprotocol-v2の`item-mutations`を公開します。
`POST /api/remote/v1/item-mutations`は設定済みwritable sourceへの`create`、
`update`、`delete`だけを受け付けます。`write` scope、aggregate revisionと一致する
`If-Match`、安定した`transaction_id`が必須です。create IDはserverが割り当て、
update/deleteには一意なcanonical IDが必要です。成功したoperationは同じper-file
CAS内でNative History evidenceを追加します。online-onlyでありreplica tombstoneは
作成しません。

### 認証付きバックアップ実行操作

Remote protocol v2 は、scheduled backup、永続 Remote audit、限定された
service-control command がすべて設定済みの場合に
`operations.backup_run` を公開できます。`POST
/api/remote/v1/operations/backup-runs` を送信できるのは、`backup:run`
scope を明示的に付与された principal だけです。組み込みの owner、admin、
write scope からはこの権限を継承しません。新しい `Idempotency-Key` を送信し、
browser session では CSRF header と same-origin の `Origin` header も送信します。
`202` は非同期実行の受理を示すだけで、local 作成や remote upload の成功を
示しません。返された `status_url` を poll し、`local` と `remote` の状態を
個別に確認してください。

request では unit、command、path、target、retention、credential を指定できません。
設定済み argv prefix には必ず `start lifetxt-backup.service` だけが追加され、
その `ExecStart` は引き続き `lifetxt backup run-scheduled` です。

```yaml
remote:
  audit_log: /var/lib/lifetxt/remote-audit.jsonl
  backup_run:
    enabled: true
    service_command: [/bin/systemctl, --no-ask-password]
    cooldown_seconds: 900
```

`NoNewPrivileges=true` を維持する system service では、この command 内で `sudo`
を使用しないでください。Linux により、その process の権限取得が禁止されます。
代わりに `service_control.remote_backup_polkit_rule_path` を、例えば
`/etc/polkit-1/rules.d/60-lifetxt-remote-backup.rules` に設定し、`server-init` で
root 所有の Polkit rule を生成します。この rule は設定済み service user、`start`
verb、`lifetxt-backup.service` の組み合わせだけを systemd D-Bus 経由で許可します。
この経路には、有効な JavaScript `.rules` backend を持つ Polkit 0.106 以降が必要です。
`/usr/bin/pkaction --version` が存在しない、失敗する、解析できない、または古い version
を返す場合、`server-init` は rule を表示・書き込みする前に fail closed します。
広い権限を与える legacy `.pkla` fallback はありません。review 済み rule を root で
install し、distribution で必要なら Polkit を reload した後、service user として
確認します。

```sh
sudo -u lifetxt /bin/systemctl --no-ask-password start lifetxt-backup.service
```

この確認で interactive authentication が要求される、または exit code が 0 以外に
なる場合は rule を削除し、Remote `backup:run` を無効のままにしてください。
`stop lifetxt-backup.service` と別 unit が引き続き拒否されることも確認します。
非対応 host でも scheduled `lifetxt-backup.timer` は独立して動作します。

別の sudo wrapper は対話的な `server-update` 用のままであり、Remote Web process
の dispatch 経路ではありません。Remote Safe Mode が無効、audit sink または runner が
利用不能、あるいは `backup.enabled` が false の場合、この操作は公開されず、
CLI/systemctl が run-now interface のままです。

共通read backendは現在次のresourceを公開します。

- `items`: text、type、project、open-only、limitで絞り込んだvisible item
- `tickets`: project、status、assigneeで絞り込んだvisible ticket。上限付きのデフォルトpage sizeとcursor pagination付き（後述）
- `ticket-detail`: `id`で指定した1件のvisible ticketの全detail（field、relation、incoming link、時間集計）。存在しないIDとvisibleでない既存IDは同一の`REMOTE_TICKET_NOT_FOUND`エラーを返す
- `projects`:同じvisible item集合から生成したproject summary
- `ticket-report`:共有ticket/project aggregation contract
- `links`: ID、direction、relationで絞り込んだrelation record
- `status`:最新のvisible status record
- `agenda`:指定期間内のvisible record
- `search`:visible item、project、personだけを対象にしたsafe search。オプトインの`fuzzy=true`parameterで、CLIの`search --fuzzy`/`find --fuzzy`や`/api/items?fuzzy=true`と同じprimitiveによる小さなタイプミス/脱字のマッチングが可能。exact matchは常に最優先で並ぶ
- `next`: `lifetxt next`・TUIの`/next`・MCPの`get_next_actions`と同じ共有定義によるactionable item。`project`・`assignee`・上限付き`limit`（既定は無制限、最大1000）で絞り込み可能。principalから見えないdependencyでblockされているitemはactionableに昇格せず除外されたままになる

未知resourceや未対応parameterはfail closedで拒否されます。すべてのresourceは同一のprincipal filteringとsource revisionを使用します。diagnosticsはseverity／codeの集計と運用checkだけを返し、record text、source path、parser messageは返しません。

```http
GET /api/remote/v1/resources/tickets?project=web&status=review&limit=50
Authorization: Bearer <token>
X-Lifetxt-Remote-Version: 2
```

### ticketsのpagination

`limit`を指定しない`tickets`requestは、visible tickets全件ではなく最大200件を返します。明示的な`limit`は従来どおり動作し、既存の上限5000件はそのままです。responseの`data`には`next_cursor`（返却した最後のticketのID。このpageでvisible setの末尾に達した場合は`null`）と`has_more`が追加されます。`next_cursor`を`cursor`として次のrequestに渡すと、既存の決定的なID順で、そのIDより後のticketだけが返されます。

複数requestにまたがってpaginationするclientは、任意で`since_revision`（以前のpageの`revision`値）を渡せます。前回以降にworkspaceが変化していた場合、異なるrevisionのpageを黙って混在させて返す代わりに`REMOTE_RESOURCE_REVISION_CHANGED`で失敗します。clientは最初のpageからpaginationをやり直してください。`since_revision`を省略した場合の挙動は今までと完全に同じです：各pageは自身の`revision`を独立して報告し、整合性checkは行われません。

```http
GET /api/remote/v1/resources/tickets?limit=50&cursor=TK-0050
Authorization: Bearer <token>
X-Lifetxt-Remote-Version: 2
```

このpagination契約は現時点で`tickets`のみに適用されます。他のresourceは上記のとおり、`limit`未指定時は無制限のままです。

## Historical Git evidence（opt-in、#728）

`GET /api/remote/v1/historical`は、`lifetxt show --revision`/`--as-of`や
`lifetxt query --revision`がlocalで既に読んでいるのと同じGit historical
evidence（`lifetxt.historical_temporal.read_historical_snapshot`）への、
bounded read-only viewを公開します。このreaderをそのまま再利用しており、
第二のGit revision/as-of解決ロジックは存在しません。

このrouteはdefaultで無効化されており、独立した2つのopt-inを要求します：

- deployment configurationで`remote.historical_reads_enabled: true`。
- requestを行うprincipalの`scopes`に明示的に`historical`が含まれること。
  単なる`read` role/scopeはhistorical accessを暗黙に許可しません。組み込みの
  すべてのroleは`historical`を明示的に追加する必要があり、これはMCPの
  `read`/`assist`/`full` permission profileが狭いgrantから広いgrantを
  決して推論しないのと同じ原則です。

#727のdisclosure policy investigationの決定どおり、公開されるselectorは
2つだけです：

```http
GET /api/remote/v1/historical?revision=<full-commit-sha>
GET /api/remote/v1/historical?as_of=2026-01-01T00:00:00Z&ref=main&limit=200
Authorization: Bearer <token>
X-Lifetxt-Remote-Version: 2
```

`revision`（exact commit）と`as_of`（bounded・deterministicなcommitter-time
cutoff、任意で`ref`）は互いに排他的で、`read_historical_snapshot`自身の
契約と一致します。`limit`は返却item数を制限します（default 200、最大
1000）。revisionの一覧表示/history-browsing endpointは存在せず、任意の
Git object IDやpathを渡す方法もありません -- serverが既に設定済みの
source fileのみが読まれます。

**disclosureは連言（conjunctive）です。** historical recordが返されるのは、
(a) そのrecord自身のhistorical `project`/`visibility`/`owner`/`groups`
metadataがrequest元のprincipalに対してaccessを許可し、かつ(b)同じIDを持つ
current recordが存在する場合はそのcurrent recordも現在のpolicy下で
accessを許可する、という両方を満たす場合のみです。両者が食い違う場合は
より制限の強い方が勝ちます -- historicalにはsharedだったが現在は
privateなrecordは拒否されたままとなり、historicalにはprivateだったが
現在はsharedなrecordも拒否されたままとなります。

Git-freeなworkspace、unknown/invalidなrevision、選択したcommit時点で
sourceが欠落している場合は`REMOTE_HISTORICAL_UNAVAILABLE`（422）で
requestが失敗します -- current stateへのfallbackは一切行いません。
すべてのhistorical readは既存の`remote.audit_log`機構を通じて記録され
（生のhistorical content、secret-shapedな値、local pathは決して記録
されません）、selector、解決済みcommit、返却/拒否件数、classification
（`served`/`denied`）を記録します。

## Dependency-free client

profile storeは`remote-profile-v3`です。version 2 profileは、TLS verificationとprotocol versionのdefaultを補ってmemory上でversion 3へmigrationします。保存する値はURL、TLS preference、protocol version、token環境変数名だけです。

```console
lifetxt remote profile-set home https://life.example.test \
  --token-env LIFETXT_REMOTE_TOKEN \
  --protocol-version 2

lifetxt remote profile-list
lifetxt remote profile-show home
lifetxt remote test home
lifetxt remote resources home
lifetxt remote get home tickets --param project=web --param status=review
lifetxt remote diagnose home
lifetxt remote snapshot home
lifetxt remote export home snapshot.json
lifetxt remote tui home
lifetxt remote profile-remove home
```

clientはrequest ID、offset-aware client time、選択したprotocol versionを送信します。protocol 2でnegotiation headerを返さないserverや、要求と異なるversionを返すserverは拒否します。

## 複数人で使う場合の画面選択

選択中の名前付きworkspaceに`collaboration`があり、`remote.enabled: true`で
principalを設定している場合、通常Web UIもworkspaceごとの認証・認可を行います。
`/`、`/planner`、`/capture`、`/state`を開くとサインイン画面へ移動します。
`/web-login`で各利用者自身のprincipal tokenを一度入力すると、tokenはopaqueな
HttpOnly browser sessionへ交換され、local/session storageには保存されません。
画面には利用者、選択workspace、role、viewerのread-only状態が表示されます。

`owner`と`editor`はprincipalに設定されたscopeの範囲で共有workspaceの通常操作を
行えます。`viewer`は読み取りのみです。認可はserver側で各requestごとに再確認され、
workspace外のserver管理APIはworkspace roleだけでは利用できません。配置全体で
共有する`api.token`やproxyのサインインは、個人認証・workspace membershipの代わりに
なりません。`person:`や`assignee:`もアクセス許可ではありません。

現時点で個人別データ保存がないPersonal Context、通知、messages、timer、work-session
routeは、複数人の通常Web UIから利用できません。per-item ACLもありません。認可された
workspace memberは、共有対象となる選択中のlife.txt source全体を閲覧できるため、
workspaceに入れるrecordを決めてからmemberを追加してください。

複数人運用の初期配置はVPNを含むprivate network内に限定し、通常Web UIをpublic
Internetへ直接公開しないでください。VPN参加資格はVPN・firewall・trusted deployment
boundaryで制限します。lifetxtは任意のproxy identity headerからVPN利用者を推測しません。
non-loopback接続にはHTTPSまたは認証済み暗号化tunnelが必要です。TLS reverse proxyを
使う場合は、実際に接続するproxyだけを`remote.trusted_proxies`へ設定してください。

`remote.enabled: true`、既存の`remote.principals`、workspaceの
`collaboration.members`を設定し、各principalのtokenを`token_env`が参照する環境変数で
渡します。設定例とRemote用の別画面については、引き続き本書の
[Workspace collaboration authorization](#ワークスペースコラボレーション認可)を参照してください。

## ワークスペースコラボレーション認可

選択中の名前付きワークスペースに `collaboration` がある場合、Remoteの
各ワークスペースreadでmembershipを再確認します。protocol-v2 snapshotと
capability responseには、認証済みprincipal自身のroleと、制限された有効権限
だけを含めます。非メンバーは拒否され、他workspaceやlocal source pathは
開示されません。通常のitem writeには、既存のRemote `write` scopeと
workspaceの `owner`/`editor` 権限の両方が必要で、その後に既存の
item/source policyとexact revisionを検証します。`viewer` はread-onlyです。
`collaboration` がない場合は従来の動作を維持します。

protocol v2では、workspace `owner` とprincipalの既存 `admin` scopeの両方を
持つ場合にメンバー管理APIを利用できます。CLIの `member-list` で構成revisionを
取得し、その値を変更コマンドにそのまま指定します。stale revisionはconflictと
なり、自動再試行せず、再度一覧を取得して判断します。

```console
lifetxt remote member-list home --workspace team
lifetxt remote member-add home --workspace team --principal bob --role editor --config-revision <revision>
lifetxt remote member-role home --workspace team --principal bob --role viewer --config-revision <revision>
lifetxt remote member-remove home --workspace team --principal bob --config-revision <revision>
```

追加できるのは設定済みprincipal IDだけです。APIはcredentialを受け取らず、
最後の有効なownerの削除・降格を拒否します。メンバー変更はserver側で
atomicな構成compare-and-setを行い、次のrequestから反映され、制限されたRemote
audit evidenceが記録されます。

認証済みの `/remote` pageには、選択中workspace、ログイン中principal、現在の
roleを表示します。権限を持つownerはそこでメンバー一覧・変更を行えます。
削除とowner降格の前に確認し、staleな構成revisionのconflict後は一覧を更新
しますが、変更の自動再試行はしません。Recent activityにはNative Historyに
actor IDがある場合に表示し、memberの改名・削除後も安定IDをfallbackとして
残します。狭い画面に対応し、ブラウザー言語に応じて日本語または英語を表示
します。招待、credential作成、presence、offline collaborationはこの初期
範囲には含みません。

## Write境界

admissionされるremote writeにはexactな`If-Match` revisionが必要です。revisionがなければ`REVISION_REQUIRED`、staleなら`REVISION_CONFLICT`になります。

`POST /api/remote/v1/write-check`は認証、write scope、browser-session CSRF／Origin、exact revisionを検証しますが、常に`authoritative_mutation: false`です。permission、privacy、event history、clock、idempotency、multi-target transaction、recoveryを完全に公開・強制できるoperationだけが、将来authoritative Remote mutationの対象になります。


書き込み可能なnon-loopback Web配置にはHTTPSまたは認証付き暗号化トンネルが必要です。
Bearer認証や`--insecure-public`は通信を暗号化しません。`serve`/`web`はUvicornのproxy処理を
無効化して直接接続元を保持するため、TLS proxyには既存の`remote.trusted_proxies`を設定します。
配置・upgrade手順は[Web通信のセキュリティ](web-transport-security.md)を参照してください。


## 添付chunkのOS方針

chunk読取りには[任意導入の安全なLinux helper](attachment-snapshot-helper.md)が必要です。
この機能はLinuxを公式対象とし、他OSは当面非公式です。必要条件を確認できない場合は
chunk取得を拒否します。既存response fieldsとoffset/limit clampを維持し、他の添付操作には
既存方針が適用されます。

## 個人ワークスペースの分離

名前付きワークスペースに `personal_owner` を指定すると、設定済みの単一 principal
だけを owner とする個人領域になります。共有領域とは別のファイルを指定してください。
既存の Remote principal と collaboration の設定に追加する例です。

```json
{
  "workspaces": {
    "alice-private": {
      "sources": ["/srv/lifetxt/private/alice/life.txt"],
      "personal_owner": "alice",
      "collaboration": {"members": {"alice": {"role": "owner"}}}
    },
    "team": {
      "sources": ["/srv/lifetxt/team/life.txt"],
      "collaboration": {"members": {"alice": {"role": "editor"}}}
    }
  }
}
```

個人領域のメンバーはサーバー設定で管理します。個人領域と他領域で同じ物理
ファイルを使う構成は拒否します。各 Web サーバーは選択した一つの workspace を
提供します。個人用と共有用を別プロセスで運用し、各入口に認証付き HTTPS または
認証済み暗号化トンネルを設定してください。両方で Remote collaboration を有効にします。
公開前に別ユーザーが個人用入口にアクセスできないことを確認してください。

添付・バックアップ・ログ・その他の保存先は別途分離し、OS 権限で保護してください。
設定済みファイルの移動や既存のアクセス権変更は行いません。保存先を変更するときは
サービスを停止して設定とファイルの所有権を確認し、再起動してください。

### 複数人ログインの試行制限

標準 Web と Remote のブラウザーログインは同じプロセス内の試行枠を共有します。
接続元ごとの上限は `remote.browser_login_rate_limit_per_minute`（既定 10）、
全体の上限は 60 秒あたり 120 回です。成功したログインも回数に含まれます。
超過時は HTTP 429 を返し、時間経過後に再試行できます。

制限はプロセス内で管理します。複数ワーカーや複数インスタンスでは共有されません。
外部公開では HTTPS と認証付き入口を使用し、プロキシ側にも試行制限を設定してください。
プロキシ経由の接続が同じ接続元として集計される場合は、利用者全体が同じ枠を使います。

### 共有 workspace の独立したメンバー監査

別の principal に workspace の `auditor` ロールと Remote の `read` scope を設定します。
Remote 側は `reader` ロールと専用のトークン環境変数を使用します。
保護された保存先に `remote.audit_log` を設定してください。
`X-Lifetxt-Remote-Version: 2` を指定して
`GET /api/remote/v1/workspace/audit?workspace=team` を呼ぶか、
`/remote` にログインして対象 workspace のメンバー操作を確認できます。
このロールには workspace の内容閲覧やメンバー管理の権限はありません。
Owner はメンバー画面または `remote member-role` と設定リビジョンで割り当てます。

取得対象は監査ログの末尾にある対象 workspace の記録です。ログ追記は失敗する場合があり、
ローテーションも行われます。空の結果は変更がなかった証明にはなりません。
長期保存には外部で保護・保管してください。サーバ管理者は設定とログを変更できるため、
サーバ管理者に対する職務分離には別途運用上の対策が必要です。
監査担当と Owner の認証情報は分離してください。
