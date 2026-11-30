// BATOCO modification, distributed under GPL-3.0-or-later with jsbeeb.
// Only separate, uncompressed, user-supplied ROM bytes are accepted.
export function ungzip() {
    throw new Error("Compressed jsbeeb assets are not supported by this integration.");
}
export const unzipSync = ungzip;
