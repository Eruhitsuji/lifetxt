# Design

The browser-safe parser remains shared by the browser and Node. The Node CLI
passes unbounded parser limits, streams regular-file input in chunks, and
renders Core-compatible text, JSON and SARIF results. Internal diagnostics carry
source positions and supplementary values without exposing implementation-only
fields in the public JSON contract. The canonical JSON diagnostic map remains
the source of truth for the generated JavaScript map.

Browser file-picker limits stay explicit because browsers cannot inspect paths
or directories that the user did not select. Core-only capabilities such as
ticket custom-field validation remain out of scope.
