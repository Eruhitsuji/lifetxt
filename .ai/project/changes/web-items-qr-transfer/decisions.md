# Decisions

- Use UTF-8 byte mode with ECI 26, medium error correction or better, a 600-byte
  payload limit, and a four-module quiet zone. This bounds the symbol density.
- Bundle Nayuki QR Code generator 1.8.0 and jsQR 1.4.0 with the upstream license
  terms and source references. No runtime fetch or browser-specific QR API is needed.
- Support PNG, JPEG, and WebP import up to 20 MB. Live camera requires browser
  permission in a secure context.
