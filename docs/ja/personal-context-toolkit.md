# Personal Context toolkit

Personal Context toolkit は、lifetxt の既存 **Personal AI Memory** 規約の上に構築する薄い決定的レイヤーです。新しいレコード種別、データベース、AIプロバイダ依存、第一級Query語彙は追加しません。

Personal Context の事実は、引き続き通常の Note として記録します。

```text
[ ] N "エディタではダークモードを好む" id:pref-editor person:self tag:preference source:user updated:2026-08-24T10:00:00+09:00
```

toolkit は既存の `person:`、`tag:`、`source:`、`updated:`、ID/link、Temporal Context、workspace、Unified Inbox を組み合わせます。

## Context Health

Personal Context の鮮度と内部整合性を確認します。

```bash
lifetxt context health
lifetxt context health --format json --pretty
```

レポートは各recordを下記の7つのcurrentness state（`current`/`future-effective`/`stale`/`superseded`/`expired`/`conflicting`/`historical-only`）のいずれかに分類します。これは共有のcurrentness resolverが計算し、`context health` 自体は独立した分類ruleを持ちません。

加えて、独立した品質上の問題として以下を報告します。

- `source:` がない
- ID参照先が存在しない、または曖昧である

既存のstaleness閾値は変更できます。

```bash
lifetxt context health --stale-after-days 30
```

Health確認はworkspaceを書き換えません。

## なぜこの情報を記憶しているのか

`context why` は、保存済みデータと決定的に導出できる情報だけを使って1件を説明します。

```bash
lifetxt context why pref-editor
lifetxt context why pref-editor --format json --pretty
```

`source:` / `updated:`、person/tag、解決されたcurrentness stateとbounded evidence/reasons（後述）、incoming/outgoing ID linkを表示します。これはLLMによる説明ではなく、モデルのchain-of-thoughtを生成・公開する機能でもありません。

## 過去を削除せずに記憶を訂正する

明示的な事実や嗜好が変わった場合は、古い履歴を書き換えずに置換候補をstageします。

```bash
lifetxt memory correct pref-editor "エディタではライトモードを好む"
```

このコマンドは Unified Inbox に pending proposal を作成します。authoritative な `life.txt` は変更しません。

提案される置換レコードも通常の Note です。該当する `person:`、`tag:`、`project:` を引き継ぎ、lifetxt が新しいIDを生成したうえで次の情報を付加します。

```text
corrects:pref-editor source:manual updated:<現在時刻>
```

通常のproposal workflowで確認・反映します。

```bash
lifetxt proposal list
lifetxt proposal show P-12345678
lifetxt proposal accept P-12345678
```

accept後は、Context Health / Context Why / Context Capsule が、新しいauthoritative recordの `corrects:pref-editor` を根拠として古い `pref-editor` を superseded と扱います。

`corrects:` はこの段階では意図的に **custom detailの規約** とします。Format 1.0 の新しい第一級keyやQuery fieldではありません。そのため通常の「未知のcustom key」に対する非blocking diagnosticが表示される場合がありますが、値はparser/serializerで保持されます。

## Currentness（派生read state）

上記3つのlifecycle stateに加えて、決定的な**currentness resolver**が各Personal Context recordをquery時に7つのderived read stateへ分類します。永続化されたstatus fieldではありません。

- `current` — 現在利用可能
- `future-effective` — `valid_from:` が評価時刻より未来
- `stale` — 既存のTemporal Context staleness rule（`stale_since`）が該当
- `superseded` — 一意のauthoritativeな置換（`corrects:` または `replaced_by:`）が存在
- `expired` — `valid_to:` が評価時刻より過去
- `conflicting` — 不正/逆転したvalidity情報、supersession cycle、または同一recordへの複数の競合置換で自動解決できない場合
- `historical-only` — 呼び出し側が明示的にhistorical contextとして要求した場合

`valid_from:`/`valid_to:` はこの段階では意図的に**custom detailの規約**です。新しいFormat 1.0やQuery vocabularyではありません。

```text
[ ] N "Q3の採用凍結が有効" id:policy-q3 person:self tag:policy valid_from:2026-07-01 valid_to:2026-09-30
```

どちらのkeyも必須ではありません。validity metadataのないファイルは今までどおり動作します。不正な値や `valid_from` が `valid_to` より後になっている場合は、暗黙に `current` にはならず `conflicting` になります。

supersessionは既存の `corrects:`/`replaced_by:` の規約をそのまま再利用します。線形chainは1つのcurrentなterminal recordへ解決され、先行recordはすべて `superseded` になります。cycleや、同じ先行recordへの複数の訂正/置換がある場合は、関係するrecordすべてが `conflicting` となり、勝者を推測することはありません。superseded/expired/conflictingなrecordが削除されることはなく、`context health` / `context why` から常に検査できます。

通常のretrieval（Context Capsule、Decision Memory）は既定で `current` のみを返します。`stale` は明示的なopt-inでのみ含めることができ、`future-effective`/`superseded`/`expired`/`conflicting`/`historical-only` は暗黙にcurrentとして提示されることはありません。

## Portable Context Capsule

AIやscriptへ渡せるboundedなprovider-independent snapshotを生成します。

```bash
lifetxt context capsule --pretty
lifetxt context capsule --tag preference --pretty
lifetxt context capsule --tag goal --limit 20 --pretty
```

既定出力はJSONです。Capsuleには次が含まれます。

- `schema: personal-context-capsule-v1`
- 選択されたcontextに対する決定的SHA-256 `revision`
- person/tag/bounds
- 決定的順序のitem records

入力とオプションが同じならrevisionも同じです。既定では `current` なrecordのみを含みます。`--include-stale` は `stale` なrecordのみを追加します -- `future-effective`、`superseded`、`expired`、`conflicting`、`historical-only` は `--include-stale` を指定しても暗黙に含まれることはありません。

Capsuleは **生成されたread-only projection** であり、新しいsource of truthではありません。ChatGPT、Claude、Gemini、ローカルLLM、IDE agent、scriptなどが利用しても、authoritative storageは引き続きlifetxt側です。

exportは明示操作ですが、外部サービスへ渡す前に選択workspaceと内容を確認してください。操作権限と情報開示ポリシーは別の問題です。

## Decision Memory

意思決定も新しいrecord kindにはせず、`tag:decision` を付けた通常のPersonal Context Noteとして扱います。

```text
[ ] N "ローカルキャッシュにはSQLiteを使う" id:decision-cache person:self tag:decision project:demo source:user updated:2026-08-24T10:00:00+09:00
```

一覧表示します。

```bash
lifetxt decisions
lifetxt decisions --project demo
lifetxt decisions --format json --pretty
```

Capsuleと同じ共有currentness filteringを利用します。既定では `current` なrecordのみを含み、`--include-stale` は `stale` なrecordのみを追加します。

## Workspace・複数ファイル

read系コマンドは通常のlifetxt workspace/path解決を利用します。

```bash
lifetxt context health --workspace personal
lifetxt context capsule --workspace personal --tag preference
lifetxt decisions --workspace personal --project demo
```

明示pathも利用できます。`memory correct` は選択されたread workspaceから対象を解決し、通常のproposal/write targetに対してstageします。authoritative mutationはproposalをacceptした時だけ発生します。

## 設計上の境界

この最初のtoolkitでは、以下は追加しません。

- Personal Context専用record kind
- `subject:`、`assertion:`、`confidence:` などの新contract
- `valid_from:`/`valid_to:` のFormat 1.x/Query昇格（custom detailの規約のまま）
- `corrects:` 用Query syntax
- 自動conflict resolutionや `last_confirmed` freshness clock
- embedding/vector storage/RAG corpus
- provider固有memory API
- AIからauthoritative Personal Contextへの自動書き込み

目的は、既存のユーザー所有plain-text memoryを、最小限の実装追加で「検査可能・訂正可能・持ち運び可能」にすることです。

### 再確認方針と鮮度

有効期間（`valid_from:` / `valid_to:`）、訂正・置換、更新日時（`updated:`）は別の証拠です。
Note の任意の詳細キー `review:never` は経過日数による定期再確認だけを抑制します。
事実が永久に正しいという宣言ではなく、訂正・失効・置換は引き続き可能です。
不正な値は通常の定期再確認に戻し、`review_policy.diagnostics` に示します。

ワークスペースの設定でタグごとに方針を明示できます。

```json
{"personal_context":{"review":{"tag_policies":{"history":{"mode":"never"},"profile":{"mode":"periodic","days":365}}}}}
```

タグ名自体に組み込みの意味はありません。記録の指定、タグ設定、従来の
`--stale-after-days` による既定値の順に適用します。複数のタグでは定期再確認を
優先し、その最短間隔を採用します。Health、Why、Capsule、Decision Memory、MCP、
Web は共通の判定を使います。`stale_fact` は更新日時から得た生の証拠であり、
`review_due` と解決済み状態が実際の再確認要否を示します。現在の設定を過去時点の
証拠として履歴表示にさかのぼって適用しません。

書き込み可能な Web 画面で「定期的な再確認をしない」を選ぶと記録単位で設定し、
「既定の再確認方針を使用」で解除できます。「まだ正しい」は `updated:` を更新する
別の操作です。
