# Design

Shared game item links retain a URL for modified clicks and use an optional
in-place handler for ordinary activation. Desk resolves the item from its scoped
response and calls its existing detail dialog. Game displays a native read-only
dialog with a link to the full interface. Both use text nodes for record fields.

Responsive form grids, dialog sizing, spacing and visible focus support narrow
screens. No new mutation endpoint or data format is introduced.
