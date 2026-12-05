# Web Items QR transfer

The Items selection supplies the same native text already exposed as `item.text`.
The optional `item.selection_text` in Web item JSON contains a standalone
serialization for indented records. This makes inferred parents explicit and
prevents the selected order from assigning a new parent. A null value for an
indented record means it could not be serialized for selected export. The
`text` field and the existing filtered export contract are unchanged.

The export dialog snapshots the selected records for review, downloads the same
text, or renders one QR. The import controls bound the image dimensions passed to
the decoder and stop the camera on completion, close, or backgrounding. The QR
payload is decoded as UTF-8 and screened for a native record prefix before the
existing scoped preview validates it. Image data and camera frames stay in the
browser. The only persistent action is the existing approved batch operation.
