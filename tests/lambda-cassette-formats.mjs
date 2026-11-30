import assert from "node:assert/strict";
import { LambdaMachine } from "../batoco-editor/assets/emulator/zx84/cores.js";

function wav(bits = 16, format = 1, channels = 1, rate = 44100, signal = [-0.75, 0.75]) {
  const frames = 100, align = bits / 8 * channels;
  const bytes = new Uint8Array(44 + frames * align), view = new DataView(bytes.buffer);
  const tag = (at, text) => bytes.set(new TextEncoder().encode(text), at);
  tag(0, "RIFF"); view.setUint32(4, bytes.length - 8, true); tag(8, "WAVE");
  tag(12, "fmt "); view.setUint32(16, 16, true);
  view.setUint16(20, format, true); view.setUint16(22, channels, true);
  view.setUint32(24, rate, true); view.setUint32(28, rate * align, true);
  view.setUint16(32, align, true); view.setUint16(34, bits, true);
  tag(36, "data"); view.setUint32(40, frames * align, true);
  for (let frame = 0; frame < frames; frame++) for (let ch = 0; ch < channels; ch++) {
    const at = 44 + (frame * channels + ch) * bits / 8, value = signal[frame % signal.length];
    if (format === 3) view.setFloat32(at, value, true);
    else if (bits === 8) view.setUint8(at, Math.round(value * 127 + 128));
    else if (bits === 16) view.setInt16(at, Math.round(value * 32767), true);
    else if (bits === 24) {
      const sample = Math.round(value * 8388607);
      bytes[at] = sample & 255; bytes[at + 1] = sample >>> 8 & 255; bytes[at + 2] = sample >>> 16 & 255;
    } else view.setInt32(at, Math.round(value * 2147483647), true);
  }
  return bytes;
}

const machine = new LambdaMachine(), tape = machine.cassette;
let layouts = 0;
for (const [format, bits] of [[1, 8], [1, 16], [1, 24], [1, 32], [3, 32]]) {
  for (const channels of [1, 2]) for (const rate of [8000, 44100]) {
    machine.mountTape(wav(bits, format, channels, rate), "good.wav");
    assert.equal(tape.state, "stopped");
    tape.play(0);
    assert.equal(tape.level(0), 0);
    assert.equal(tape.level(Math.ceil(3_250_000 / rate)), 1);
    layouts++;
  }
}
tape.pause(1000);
const paused = tape.seconds;
tape.sync(5000);
assert.equal(tape.seconds, paused);
assert.equal(tape.level(5000), 0);
tape.play(5000);
tape.sync(3_250_000);
assert.equal(tape.state, "ended");
assert.equal(machine.cassetteLoadCount, 0, "Transport EOF is not native ROM LOAD success");
assert.equal(tape.seconds, tape.duration);
tape.rewind(3_250_000);
assert.equal(tape.seconds, 0);
assert.equal(tape.state, "stopped");

const mutate = change => { const bytes = wav(); change(new DataView(bytes.buffer)); return bytes; };
for (const bytes of [
  new Uint8Array(12), wav().slice(0, -1),
  mutate(v => v.setUint16(20, 6, true)), // compressed format must not be read as PCM
  mutate(v => v.setUint32(28, 1, true)),
  mutate(v => v.setUint16(32, 7, true)),
  mutate(v => v.setUint32(40, 9999999, true)),
  mutate(v => v.setUint16(22, 0, true)),
  wav(16, 1, 1, 44100, [0]),
  wav(32, 3, 1, 44100, [NaN, 0.75]),
  new Uint8Array(32 * 1024 * 1024 + 1)
]) {
  assert.throws(() => machine.mountTape(bytes, "bad.wav"));
  assert.equal(tape.name, "good.wav", "Failed import must preserve the previous cassette");
  assert.equal(tape.state, "stopped");
}
machine.destroy();
assert.equal(tape.state, "empty");
assert.equal(tape.duration, 0);
console.log(`Passed ${layouts} mono/stereo PCM/float layouts, cassette transport, malformed/silent/oversized WAV rejection and cleanup.`);
