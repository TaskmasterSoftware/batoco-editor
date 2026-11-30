# JSSpeccy 3.2 third-party notice

JSSpeccy 3.2.0 is by Matt Westcott. Its upstream README and `COPYING` state
that it is licensed under GNU GPL version 3. Upstream source:
<https://github.com/gasman/jsspeccy3/tree/v3.2>.

This project includes the upstream source tree, upstream release runtime, and
the full GPL-3.0 license. The local embedded source and release bundle are
modified to accept a user-supplied Spectrum 48K ROM, expose TAP-byte loading,
and avoid automatic ROM downloads. See `source/runtime/jsspeccy.js` and
`patch-release.py` for the corresponding changes.

Upstream ROM images are deliberately excluded. Users must provide a ROM image
they have permission to use. No ROM image is stored in this distribution.

The upstream `package.json` declares `ISC`, which conflicts with the upstream
README and included GPL `COPYING`. This distribution follows the explicit
upstream README and COPYING notices; verify the upstream licensing before
redistributing the emulator separately.
