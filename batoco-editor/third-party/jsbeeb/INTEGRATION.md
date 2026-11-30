# jsbeeb local-only source integration

Upstream: https://github.com/mattgodbolt/jsbeeb
Version: 1.9.1, revision `4a8f2979d6d57309d8b07e69ebfeb5b5ed1a833e`.
Copyright: Matt Godbolt and the jsbeeb contributors; includes work based on
Tom Walker's B-em, notably the teletext implementation and software glyphs.

## Core rights

Distributed under **GPL-3.0-or-later**, as specified by upstream package.json,
with the complete GPL text in COPYING and all source for this dependency
closure. The upstream README at this revision has a stale MIT paragraph
pointing at a nonexistent LICENSE; it is retained unmodified for provenance,
**not** relied on as an MIT grant. The current upstream project explicitly
documents GPL-3.0-or-later. Treat this integration, including its loader and
runner, as GPL-3.0-or-later, not MIT. This notice does not relicense unrelated
editor code.

Only the JavaScript modules in SOURCE-MANIFEST.txt were copied, plus the three
upstream provenance/licence files. This includes jsbeeb's UEF tape reader for
local cassette playback. No public assets, fonts, ROM directory, sample
programs, games, test data or third-party package is copied.
`teletext_data.js` is jsbeeb's software glyph implementation, attributed to
B-em; it is not an Acorn firmware dump.

Local changes in `src/utils.js`:

- pako and fflate imports are replaced with the local `disabled-io.js`,
  which rejects archive decoding explicitly.
- `loadData` always rejects. The core cannot obtain missing firmware or other
  assets from upstream URLs, local paths, or an emulator package.
- Unused upstream I/O helper definitions remain as source for a small,
  auditable patch; the public loader cannot dispatch to them.

The editor consumes these native ES modules directly. There is **no build
step**, dependency install, CDN, service worker, npm runtime, WebAssembly,
cross-origin isolation header or optional PHP extension.

To refresh, use `tools/vendor-jsbeeb.py` against the exact pinned checkout
and reapply/review the above local-only patch. Audit the dependency closure,
licence notices and firmware exclusion again on any update.

## Firmware rights — separate, not cleared by GPL

No Acorn OS, BBC BASIC, DFS, Master or Electron firmware is included.
The presence of firmware in upstream jsbeeb is not permission to redistribute
or use it. Prepared paths accept only separate, uncompressed, 16 KiB
user-provided images. Model B uses OS 1.2 and BASIC II; Master 128 uses
MOS 3.20 and BASIC IV. Users must have permission to use those images; the
picker cannot establish ownership or permission. Size and role labels likewise
cannot establish a compatible ROM's identity.

The user supplied separate MOS 3.20, Master Terminal 1.20, BASIC 4.00 and
Acorn 1770 DFS 2.45 images and confirmed permission for emulator testing.
Those files remain outside the repository and are never included in downloads.
Testing permission is not a redistribution licence. The user also supplied
Model B OS 1.2/BASIC II images for a separate real test; neither result verifies
Model A or Electron. See `tests/BBC-ROM-TESTING.md` for firmware roles, rights
scope and reproducible checks.
