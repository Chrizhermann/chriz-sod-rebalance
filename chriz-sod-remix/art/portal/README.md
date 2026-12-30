# Avernus Basalt Tower Lower Chamber (`BD4600`) Portal Artwork

Replaces the mechanical elevator iron grate and all four hanging chains in
`BD4600` (Basalt Tower interior) with continuous weathered Avernus basalt
flagstones and seamless cavern rock wall behind the removed chains, leaving the
four flaming corner braziers, upper-right stone plinth, pillars, magma fall, and
all untouched tiles byte-identical to vanilla.

- `CSR285A.PVRZ` (page 90 -> `B460090.PVRZ`) and `CSR285B.PVRZ` (page 91 ->
  `B460091.PVRZ`): two `1024x1024` DXT1 contiguous 2D map-layout PVRZ pages
  (rows `0..13` and `14..21` with full `64px` real-map neighbor margins on all
  sides to prevent OpenGL bilinear seam bleed) holding all 175 modified tiles
  for Enhanced Edition TIS V2.
- `CSR285.PAL`: 175 palette-based `5120`-byte tile records (classic TIS V1
  fallback).
- `manifest.json`: tile slot index, `(tx, ty)` grid coordinates, page, pixel
  offsets, and SHA-256 digests.
- Companion patches in `lib/comp285_visuals.tpa` clear the seven orphaned
  elevator chain and grate-rail wall polygons in `BD4600.WED` (matched by
  bounding box) and switch metal-grate searchmap footsteps (`4`) to stone (`7`)
  in `BD4600SR.BMP`.
