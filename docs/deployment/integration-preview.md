# Deployment integration preview

The dedicated Ubuntu profile can compose optional, read-only plans. The
existing beginner-local workflow remains unchanged. No services, network
connections, credentials or system settings are accessed by the preview.

```sh
lifetxt server-profile --mode dedicated-ubuntu --server-config server.json \
  --enable email-notify --integration-plan integrations.json --format json
```

An example declaration follows. Paths and accounts must be adapted to the
installation. Keep this file private when it describes your environment.

```json
{
  "email": {
    "data_root": "/srv/lifetxt",
    "executable": "/opt/lifetxt/bin/lifetxt",
    "input_path": "/srv/lifetxt/life.txt",
    "application_config": "/srv/lifetxt/config.json",
    "environment_file": "/etc/lifetxt/notify.env",
    "service_user": "lifetxt",
    "service_group": "lifetxt"
  }
}
```

For `--enable ics-sync`, add an `ics` object with `data_root`,
`executable`, `environment_file`, `service_user`, `service_group` and
`feeds`. Each feed contains `name`, `url_env`, `interval_minutes`,
`tags` and `timezone`. Use environment variable names for URLs.
An optional `backup` object contains a `backup_schedule` declaration
accepted by the backup schema validator. An optional `connection` object
contains `config` and `facts` for static assessment of the selected
`--access` and `--proxy`. Do not include credentials in declarations.

The result contains redacted summaries and outstanding checks. A successful
preview grants no permission to deploy. External access without a connection
declaration is blocked. TLS, VPN startup, authentication, proxy headers and
firewall behavior require actual environment verification and approval.

## Internal verification

The explicit internal backup runner records redacted evidence in an existing
owner-only directory. An existing record or lock blocks a repeat run until
review. A crash can leave a started record or lock, and evidence is not used
to skip transfers after restart. Reconcile remote state before retrying.
The optional isolated restore check downloads into a private temporary
directory, verifies the archive, restores there and checks file hashes.
Temporary data is removed on normal completion. Use an approved environment
for any actual transfer or download.

The internal ICS preview accepts an already fetched complete snapshot,
converts it and merges only matching feed markers. It preserves missing
events. The caller must independently establish snapshot completeness and
file ownership. This preview does not fetch URLs or write authoritative data.

## Operational boundaries

The preview does not install units, enable timers, modify server-init apply
behavior, send email, or enable soft deletion. Connecting these capabilities
to production scheduling requires Security/Operations approval, ownership
and permission checks, independent review and real service tests. Drive/S3,
SMTP, ICS endpoints and TLS/VPN remain environment-specific checks.
