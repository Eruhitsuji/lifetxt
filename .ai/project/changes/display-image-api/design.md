# Design: optional PBM P4 display image API

## Summary

Add 
`GET /api/display/v1/image.pbm?width=240&height=320&margin=8&lang=ja` as a
read-only, full-frame response. It consumes the same bounded data projection as
`GET /api/display/v1/snapshot`, and it does not render the HTML `/display`
page. PBM P4 is selected because it needs no image decoder on the client and
its raster has deterministic row packing and pixel polarity.

## API and cache contract

- Width and height are required, strict decimal integers in 16..1024. The
  product may not exceed 320,000 pixels. Margin is an optional 0..64 integer,
  defaulting to 8; it is capped to leave content room on tiny screens.
- `lang` accepts `en` or `ja`. `show`, `title`, `limit`, `horizon`, `area`, and
  `saved_view` reuse the current settings and scope rules. Aspect ratio selects
  portrait or landscape layout. No named server profiles or rotation option
  are needed in v1.
- The body is `P4\n<width> <height>\n` plus packed rows. Each row starts at a
  byte boundary, pixels are MSB first, 1 is black and 0 is white. Unused tail
  bits are white. A 240x320 raster is exactly 9,600 bytes.
- `ETag` hashes the display revision and every effective render input. It also
  includes the evaluated minute when clock or updated time is visible. A weak
  `If-None-Match` match or `*` returns 304 before rasterization.
- Successful responses use `Content-Type: image/x-portable-bitmap`, exact
  `Content-Length`, `Cache-Control: private, no-cache`, and
  `Vary: Authorization, Cookie`. Errors use generic JSON and `no-store`.

## Layout and fonts

Content order follows the browser Display surface: title and clock, date,
next-event, status, tasks, and update time. Text is rendered as one line per
row. Font sizes scale against the requested canvas; long rows receive an
ellipsis. Available height is distributed round-robin across the visible event,
status, and task sections. If the canvas cannot fit all rows, later rows or
sections are omitted. No text is fetched outside the bounded snapshot.

Pillow is imported only while rendering and is provided by the opt-in
`display-image` extra. The package includes Noto Sans JP Regular version 2.004
(8,566,156 bytes; static subset generated from all Unicode cmap entries of the
Japanese face) and Noto Sans Symbols2 version 2.003 (656,852 bytes), each with
its OFL 1.1 notice. The bundled font assets add 9,223,008 uncompressed bytes.
Font rendering is deterministic across servers; no system font installation is
required. Symbol-category characters use Symbols2; Japanese/Latin use the JP
font. Unsupported glyphs use the font replacement glyph. `lifetxt/fonts/README.md`
records source, version, transformation, and license details.

## Resource and security boundaries

Geometry is rejected before image allocation. PBM output is bounded to 40,000
raster bytes and rendering uses at most two simultaneous process-local slots.
An unavailable optional dependency and saturated renderer return 503; saturation
adds `Retry-After: 1`. Source data failures are generic 503s. No raw parser
diagnostics, source paths, or item details are copied into errors.

The route uses the current server auth middleware and never accepts credentials
in query parameters. The shared `api.token` is not a restricted device token.
The supported initial topology is private/LAN use under the configured auth
boundary; internet-facing device access is blocked by policy until a dedicated
read-only credential contract exists. Remote clients must use HTTPS and verify
the server certificate. No browser CORS or auth exemption is added.

## Compatibility and rollback

The JSON snapshot and browser `/display` remain unchanged. The renderer is
optional, and its dependency does not affect normal installs. Reverting the PR
removes the image route and packaged assets without data migration or recovery.
