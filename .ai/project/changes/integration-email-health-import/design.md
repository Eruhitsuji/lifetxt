# Manual email and Apple Health import

This change adds two fixed local adapter variants so existing adapter IDs keep
their established preview behavior. `eml-text` parses the full bounded MIME
message, uses Subject as an open Task title, and includes only decoded
`text/plain` parts without attachment filenames. HTML and links are inert and
ignored. From is not an identity assertion.

`apple-health-daily` accepts an expanded Apple Health XML export and reads only
direct `HealthData/Record` attributes. It groups records by type, the date
written in each record's start timezone, and unit. Quantity types produce
count/sum/mean/min/max; other types produce count and summed duration. The
candidate does not contain raw sample values, category codes, sourceName,
device metadata or sample identifiers. Limits remain bounded by the common
file, element, type and item caps.

Both adapters emit ordinary validated Items and flow through the existing
local profile, isolated proposal store, explicit review and revision-checked
accept path. A preview has no persistence. Staging stores normalized candidate
content locally; accepting writes it to life.txt. Therefore accepted Health
summaries inherit the workspace's existing backup, sharing, export and delete
behavior. No encryption claim is added.

Compatibility adapters `eml` and `apple-health-xml` remain unchanged. No
network, provider credentials, HealthKit, scheduler, polling, automatic
acceptance, sync or public API is introduced. Rollback is revert.
