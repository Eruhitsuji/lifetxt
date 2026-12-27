# Decisions

## D1: PBM P4 is the sole v1 format

Decision: Return a PBM P4 body with `image/x-portable-bitmap`.

Reason: Packed 1-bit rows make 240x320 exactly 9,600 raster bytes, and the
format defines MSB-first ordering and black/white polarity. The client only
needs a small header parser and can stream rows. A custom raw format adds
protocol ownership; BMP adds palette/orientation details; PNG adds decoder
cost on the lowest-resource target.

## D2: Request dimensions rather than named display profiles

Decision: Require width and height; derive orientation from their aspect ratio.

Reason: A standalone LCD client has its geometry at request construction time.
Named profiles create another server configuration surface without improving
the first contract. The request is bounded before allocation.

## D3: Reuse the existing display projection

Decision: Use `build_display_snapshot`, `resolve_display_settings`, and the
existing read-scope contract.

Reason: Browser and image surfaces must show the same bounded record projection
and settings without a second data-selection implementation.

## D4: Pillow and fonts are opt-in package assets

Decision: Add the `display-image` optional extra with Pillow and package Noto
Sans JP plus Noto Sans Symbols2 under their OFL notices.

Reason: Server-side Japanese rendering must be deterministic without fonts on
the ESP32 or a host-specific font installation. Keeping Pillow outside base
and ordinary web extras preserves current installation weight for other users.

## D5: Private revalidation and bounded rendering

Decision: Hash the current revision and render settings for ETag, support 304,
limit the frame to 320,000 pixels and cap simultaneous renders at two.

Reason: ETag avoids transferring unchanged images while recomputing the small
snapshot. Fixed geometry and concurrency bounds constrain memory and CPU.

## D6: Keep remote auth limits explicit

Decision: Reuse the current API auth middleware; never accept URL credentials;
document private/LAN use and block public remote device use until a
device-scoped read-only credential exists.

Reason: The current shared `api.token` is not least-privilege for firmware.
HTTPS certificate verification protects remote transport but does not reduce
the impact of a leaked shared token.

## D7: Full-frame updates only

Decision: Do not add region-diff or push update behavior in v1.

Reason: A stable full-frame ETag is sufficient for first deployment. Partial
updates need LCD-specific addressing and panel semantics that the server does
not know.
