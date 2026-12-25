# Local integration preview

Parent #2190; task #2191. This is the first local-only vertical slice.
Registry entries bind an immutable AdapterDescriptor to a handler of bytes
returning Preview. The CLI explicitly selects the adapter and regular file,
reads with byte bounds, then emits JSON. Default item preview omits record
text; explicit --show-candidates reveals potentially private text locally.
Health XML counts typed direct Record children with bounded depth, elements
and types. Entity declarations and external DTDs are rejected; internal Apple
DTD element definitions are accepted. No input-controlled code, external
URL traversal, archive expansion, attachment reading or network access.
The source is never rewritten. Existing conversion decoders and validators
own item semantics; native directives are refused rather than silently lost.
This is not a full workspace-context validation or synchronization contract.

Future state/Inbox adapters require separate review: existing Inbox
load/modify/save and accept/mark transitions do not establish concurrent
idempotency or cross-store crash recovery; health/privacy restrictions also
need coverage across existing report/backup/MCP export paths. Do not falsely
certify these via preview. Rollback is reverting this PR; no data migration
or cleanup is necessary.
