import { parseWav } from '@/media/tape/wav.ts';

const CLOCK = 3_250_000;
const LIMIT = 32 * 1024 * 1024;
export type LambdaTapeState = 'empty' | 'stopped' | 'playing' | 'paused' | 'ended';

/** Sample-timed cassette input. No ROM traps, memory injection or Web Audio. */
export class LambdaCassette {
  private samples = new Uint8Array(0);
  private rate = 1;
  private position = 0;
  private lastClock = 0;
  state: LambdaTapeState = 'empty';
  name = '';

  mount(bytes: Uint8Array, name: string, clock: number): void {
    if (bytes.length > LIMIT) throw new Error('Lambda WAV tapes must be no larger than 32 MiB.');
    // Validate before the shared reader allocates its mono sample buffer.
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const tag = (at: number) => String.fromCharCode(...bytes.subarray(at, at + 4));
    if (bytes.length < 44 || tag(0) !== 'RIFF' || tag(8) !== 'WAVE' ||
        view.getUint32(4, true) + 8 > bytes.length) throw new Error('Supply a complete RIFF/WAVE cassette recording.');
    const end = view.getUint32(4, true) + 8;
    let rate = 0, align = 0, length = 0, formatSeen = false, dataSeen = false;
    for (let at = 12; at < end;) {
      if (at + 8 > end) throw new Error('Truncated WAV chunk header.');
      const size = view.getUint32(at + 4, true), body = at + 8;
      if (body + size > end) throw new Error('Truncated WAV audio/chunk.');
      if (tag(at) === 'fmt ') {
        if (formatSeen || size < 16) throw new Error('Invalid or repeated WAV format chunk.');
        formatSeen = true;
        const encoding = view.getUint16(body, true), channels = view.getUint16(body + 2, true);
        rate = view.getUint32(body + 4, true);
        const bits = view.getUint16(body + 14, true);
        align = view.getUint16(body + 12, true);
        if (!(encoding === 1 && [8, 16, 24, 32].includes(bits) || encoding === 3 && bits === 32) ||
            ![1, 2].includes(channels) || rate < 8000 || rate > 192000 ||
            align !== channels * bits / 8 || view.getUint32(body + 8, true) !== rate * align) {
          throw new Error('Use uncompressed PCM WAV (8/16/24/32-bit) or 32-bit float, mono/stereo, 8–192 kHz.');
        }
      } else if (tag(at) === 'data') {
        if (dataSeen) throw new Error('Multiple WAV audio chunks are not supported.');
        dataSeen = true;
        length = size;
      }
      at = body + size + (size & 1);
    }
    if (!formatSeen || !dataSeen || !length || length % align || length / align / rate > 1200) {
      throw new Error('WAV needs complete audio samples and must be no longer than 20 minutes.');
    }
    const { samples, sampleRate } = parseWav(bytes.subarray(0, end));
    let sum = 0, min = Infinity, max = -Infinity;
    for (const value of samples) {
      if (!Number.isFinite(value)) throw new Error('WAV contains invalid audio samples.');
      sum += value; min = Math.min(min, value); max = Math.max(max, value);
    }
    if (max - min < 0.02) throw new Error('The WAV is silent or has no usable cassette signal.');
    const mean = sum / samples.length;
    const threshold = mean + Math.max(max - mean, mean - min) * 0.2;
    const levels = Uint8Array.from(samples, value => value > threshold ? 1 : 0);
    // Commit only after successful decoding: a bad replacement keeps the old tape.
    this.samples = levels;
    this.rate = sampleRate;
    this.position = 0;
    this.lastClock = clock;
    this.name = name;
    this.state = 'stopped';
  }

  sync(clock: number): void {
    if (this.state === 'playing') {
      this.position = Math.min(this.samples.length,
        this.position + Math.max(0, clock - this.lastClock) * this.rate / CLOCK);
      if (this.position >= this.samples.length) this.state = 'ended';
    }
    this.lastClock = clock;
  }

  level(clock: number): number {
    this.sync(clock);
    return this.state === 'playing' ? this.samples[Math.floor(this.position)] ?? 0 : 0;
  }
  play(clock: number): void {
    this.sync(clock);
    if (!this.samples.length) throw new Error('Import a WAV cassette first.');
    if (this.state === 'ended') this.position = 0;
    this.state = 'playing';
  }
  pause(clock: number): void { this.sync(clock); if (this.samples.length) this.state = 'paused'; }
  rewind(clock: number): void {
    this.position = 0; this.lastClock = clock;
    if (this.samples.length) this.state = 'stopped';
  }
  eject(): void {
    this.samples = new Uint8Array(0); this.position = 0; this.name = ''; this.state = 'empty';
  }
  get seconds(): number { return this.position / this.rate; }
  get duration(): number { return this.samples.length / this.rate; }
}
