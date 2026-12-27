# Bundled display fonts

- `NotoSansJP-Regular.ttf`: Noto Sans CJK JP Regular, upstream font version
  2.004, © 2014–2021 Adobe. The file is a static Unicode-cmap subset extracted
  from face 0 of the Noto CJK Regular collection and subset with FontTools
  4.61.1. The subset preserves the full cmap exposed by the Japanese face and
  drops hinting and layout tables that are not used by Pillow's plain-text
  raster renderer. The source font is licensed under SIL OFL 1.1; see
  `NotoSansJP-OFL.txt`.
- `NotoSansSymbols2-Regular.ttf`: Noto Sans Symbols2 Regular, upstream font
  version 2.003, © 2017 Google Inc. The unmodified font is licensed under SIL
  OFL 1.1; see `NotoSansSymbols2-OFL.txt`.

The Japanese face includes Latin and common punctuation. Symbol-category
characters use Noto Sans Symbols2. Unsupported glyphs are rendered through the
Japanese font's replacement glyph. The fonts are assets, not Python runtime
imports; Pillow is needed only when the image endpoint is used.
