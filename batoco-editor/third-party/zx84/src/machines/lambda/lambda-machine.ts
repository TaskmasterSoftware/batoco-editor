import { Z80 } from '@/cores/z80.ts';
import { Zx8xKeyboard } from '@/machines/zx8x/keyboard.ts';
import { LambdaCassette } from './cassette.ts';
import { Audio } from '@/audio.ts';
import { AudioMixer } from '@/machines/shared/audio-mixer.ts';

const DFILE = 0x407d;
const PROGRAM = 0x4396;
const WIDTH = 320;
const HEIGHT = 240;
const LAMBDA_CPU_HZ = 3_250_000;
const CHARS = '           " $  ()><=+-*/;,.0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';
// Conventional Lambda colour-module order: B, G, R (not Spectrum's B,R,G).
const PALETTE = [0xff000000, 0xffff0000, 0xff00ff00, 0xffffff00,
  0xff0000ff, 0xffff00ff, 0xff00ffff, 0xffffffff];

/**
 * Lambda 8300 with optional colour module, 16 KiB RAM expansion.
 *
 * Reuses only the Z80 and the physical 8x5 keyboard matrix, not ZX81 ROM
 * entry points, system-variable interpretation, font memory or BASIC parser.
 * Hardware references and limitations: tests/LAMBDA-ROM-TESTING.md.
 */
export class LambdaMachine {
  readonly model: 'lambda8300' | 'lambda8300colour';
  readonly cpu = new Z80();
  readonly keyboard = new Zx8xKeyboard();
  readonly cassette = new LambdaCassette();
  audio = new Audio();
  private readonly mixer = new AudioMixer(LAMBDA_CPU_HZ);
  readonly ram = new Uint8Array(0x4000);
  private rom = new Uint8Array(8192);
  private characters = new Uint8Array(512);
  private readonly pixels = new Uint8Array(WIDTH * HEIGHT * 4);
  private readonly words = new Uint32Array(this.pixels.buffer);
  private nmiEnabled = false;
  private fetching = false;
  private frameEnd = 0;
  private disposed = false;
  private readonly colourRam = new Uint8Array(1024);
  private colourEnabled = false;
  private characterLine = 0;
  private characterCode = 0;
  private tapeHeaderSeen = false;
  private speakerBit = 0;
  private speakerToggles = 0;
  private audioEnabled = false;
  private lastAudioT = 0;
  cassetteLoadCount = 0;
  readonly frameWidth = WIDTH;
  readonly frameHeight = HEIGHT;
  readonly services = {
    input: {
      keyDown: (event: {code: string}) => this.keyboard.handleKeyEvent(event.code, true),
      keyUp: (event: {code: string}) => this.keyboard.handleKeyEvent(event.code, false),
      releaseAll: () => this.keyboard.reset()
    },
    debug: { ocr: () => this.screenText() }
  };

  constructor(readonly colour = false) {
    this.model = colour ? 'lambda8300colour' : 'lambda8300';
    this.cpu.read8 = address => {
      const opcode = this.fetching;
      const value = this.readByte(address, opcode);
      this.fetching = false;
      return opcode && address >= 0x8000 && (value & 0x40) === 0 ? 0 : value;
    };
    this.cpu.write8 = (address, value) => {
      address &= 0xffff;
      if (this.colour && address >= 0x2000 && address < 0x4000) {
        this.colourRam[address & 1023] = value;
        if (address >= 0x3000) this.colourEnabled = (address & 1) !== 0;
        return;
      }
      const decoded = address & 0x7fff;
      if (decoded >= 0x4000) {
        this.ram[decoded - 0x4000] = value;
        // Both native ROM LOAD routines increment the recorded VERSN $FF to
        // $00 only after the entire memory image has arrived. Observe this;
        // never trap LOAD or declare success merely because audio ended.
        if (decoded === 0x4009 && this.cassette.state === 'playing') {
          if (value === 0xff) this.tapeHeaderSeen = true;
          else if (value === 0 && this.tapeHeaderSeen) {
            this.cassetteLoadCount++;
            this.tapeHeaderSeen = false;
          }
        }
      }
    };
    this.cpu.portInHandler = port => {
      const low = port & 0xff;
      if (low === 0xf5) {
        this.syncAudio(this.cpu.tStates);
        this.speakerBit ^= 1;
        this.speakerToggles++;
      }
      if (low === 0xf6) return this.characters[this.characterCode * 8 + this.characterLine];
      return 0x60 | this.keyboard.read(port >>> 8) |
        (low === 0xfe ? this.cassette.level(this.cpu.tStates) << 7 : 0);
    };
    this.cpu.portOutHandler = (port, value) => {
      if ((port & 0xff) === 0xf5) this.characterLine = value & 7;
      if ((port & 0xff) === 0xf6) this.characterCode = value & 63;
      if ((port & 0xff) === 0xfe) this.nmiEnabled = true;
      if ((port & 0xff) === 0xfd) this.nmiEnabled = false;
    };
    this.reset();
  }

  readByte(address: number, opcode = false): number {
    address &= 0xffff;
    if (this.colour && ((address >= 0x2000 && address < 0x4000) ||
        (!opcode && address >= 0xc000 && address < 0xe000))) {
      return this.colourRam[address & 1023];
    }
    const decoded = address & 0x7fff;
    return decoded < 0x4000 ? this.rom[decoded & 0x1fff] : this.ram[decoded - 0x4000];
  }

  loadROM(rom: Uint8Array, characters: Uint8Array): void {
    if (rom.length !== 8192 || characters.length !== 512) {
      throw new Error('Lambda requires an 8 KiB BASIC ROM and a separate 512-byte character ROM.');
    }
    // INITIAL is a Lambda ROM entry, not a portable ZX81 entry point. Reject
    // other firmware instead of jumping into an unrelated BASIC implementation.
    const initial = this.colour
      ? [0xed, 0x56, 0xaf, 0x32, 0x19, 0x40, 0x32, 0x2d, 0x40, 0x32, 0x01, 0x30]
      : [0x2a, 0x04, 0x40, 0x2b, 0x36, 0x3e, 0x2b, 0xf9];
    if (!initial.every((value, index) => rom[this.initialAddress + index] === value)) {
      throw new Error(`This BASIC ROM does not match the supported ${this.colour ? 'colour' : 'monochrome'} Lambda 8300 startup routine.`);
    }
    this.rom = rom.slice();
    this.characters = characters.slice();
  }

  reset(preserveTape = false): void {
    if (preserveTape) this.cassette.rewind(0);
    else this.cassette.eject();
    this.tapeHeaderSeen = false;
    this.cassetteLoadCount = 0;
    this.cpu.reset();
    this.ram.fill(0);
    this.keyboard.reset();
    this.nmiEnabled = false;
    this.frameEnd = 0;
    this.colourRam.fill(0);
    this.colourEnabled = false;
    this.characterLine = 0;
    this.characterCode = 0;
    this.speakerBit = 0;
    this.speakerToggles = 0;
    this.lastAudioT = this.cpu.tStates;
    this.mixer.reset();
    this.words.fill(0xff000000);
  }

  loadProgram(data: Uint8Array): void {
    if (data.length < PROGRAM - 0x4009 + 1 || data.length + 0x4009 > 0x7c00 ||
        data[0] !== 0xff || data[3] !== 0x96 || data[4] !== 0x43) {
      throw new Error('Supply a native Lambda .p image with its fixed display file and program at $4396.');
    }
    this.boot();
    this.ram.set(data, 9);
    // The colour ROM's LOAD completion increments VERSN ($FF on tape) to
    // $00. INITIAL also tests its bit 0 for cartridge startup; leaving the
    // saved $FF would jump into colour RAM at $2000 instead of BASIC.
    if (this.colour) this.ram[9] = 0;
    this.cpu.pc = this.initialAddress;
    this.cpu.halted = false;
    this.cpu.iff1 = false;
    this.cpu.iff2 = false;
    this.nmiEnabled = false;
    for (let frame = 0; frame < 50; frame++) this.tick();
  }

  boot(preserveTape = false): void {
    this.reset(preserveTape);
    // Allow the actual Lambda ROM to establish the omitted RAMTOP and mode
    // bytes, then restore the native memory image and enter its INITIAL path.
    for (let frame = 0; frame < 100; frame++) this.tick();
    if ((this.readByte(0x4004) | this.readByte(0x4005) << 8) !== 0x8000 ||
        this.readByte(DFILE) !== 0x76) {
      throw new Error('The Lambda ROM did not initialize its 16 KiB RAM and fixed display file.');
    }
  }

  mountTape(bytes: Uint8Array, name: string): void {
    this.cassette.mount(bytes, name, this.cpu.tStates);
    this.tapeHeaderSeen = false;
    this.cassetteLoadCount = 0;
  }

  async startAudio(volume = 0.6): Promise<void> {
    if (this.disposed) throw new Error('The Lambda emulator has been closed.');
    if (typeof AudioContext === 'undefined') throw new Error('This browser does not provide audio output.');
    this.audio.setVolume(0);
    try {
      await this.audio.init();
      if (this.disposed) throw new Error('The Lambda emulator has been closed.');
      if (this.audio.ctx?.state !== 'running') throw new Error('The browser has not allowed audio playback.');
      this.mixer.init(this.audio.sampleRate);
      this.mixer.reset();
      this.lastAudioT = this.cpu.tStates;
      this.audioEnabled = true;
      this.audio.setVolume(volume);
    } catch (error) {
      this.audioEnabled = false;
      this.audio.setVolume(0);
      this.audio.destroy();
      if (!this.disposed) this.audio = new Audio();
      throw error;
    }
  }

  setAudioVolume(volume: number): void { this.audio.setVolume(volume); }
  get audioActive(): boolean { return this.audioEnabled; }
  get speakerToggleCount(): number { return this.speakerToggles; }

  private syncAudio(tStates: number): void {
    const elapsed = tStates - this.lastAudioT;
    if (elapsed <= 0) return;
    if (this.audioEnabled) {
      this.mixer.accumulate(this.speakerBit, elapsed);
      this.mixer.generateSamples(this.audio, null, false);
    }
    this.lastAudioT = tStates;
  }

  tick(): void {
    if (this.disposed) return;
    for (let line = 0; line < 312; line++) {
      this.frameEnd += this.colour ? 208 : 207;
      if (this.nmiEnabled) this.cpu.nmi();
      while (this.cpu.tStates < this.frameEnd) {
        this.fetching = true;
        this.cpu.step();
        this.fetching = false;
        this.syncAudio(this.cpu.tStates);
        if (this.cpu.iff1 && !this.cpu.eiDelay && ((this.cpu.r - 1) & 0x40) === 0) {
          this.cpu.interrupt();
        }
      }
    }
    this.cassette.sync(this.cpu.tStates);
    this.render();
  }

  private render(): void {
    const coloured = this.colour && this.colourEnabled;
    this.words.fill(coloured ? PALETTE[(this.colourRam[DFILE & 1023] >>> 4) & 7] : 0xff000000);
    for (let row = 0; row < 24; row++) {
      for (let col = 0; col < 32; col++) {
        const code = this.readByte(DFILE + 1 + row * 33 + col);
        const inverse = (code & 0x80) !== 0;
        // The colour ROM writes the attribute one byte ahead of the display
        // character (also in CLS). Account for that video-pipeline offset;
        // otherwise each line's first character inherits the border colour.
        const attr = this.colourRam[(DFILE + 2 + row * 33 + col) & 1023];
        const ink = coloured ? PALETTE[attr & 7] : 0xffffffff;
        const paper = coloured ? PALETTE[(attr >>> 4) & 7] : 0xff000000;
        for (let y = 0; y < 8; y++) {
          const bits = this.characters[(code & 63) * 8 + y];
          const offset = (24 + row * 8 + y) * WIDTH + 32 + col * 8;
          for (let x = 0; x < 8; x++) {
            this.words[offset + x] = Boolean(bits & (128 >>> x)) !== inverse ? ink : paper;
          }
        }
      }
    }
  }

  screenText(): string {
    return Array.from({length: 24}, (_, row) =>
      Array.from({length: 32}, (_, col) => CHARS[this.readByte(DFILE + 1 + row * 33 + col) & 63] ?? '?').join('').trimEnd()
    ).join('\n').trimEnd();
  }

  framePixels(): Uint8Array { return this.pixels; }
  private get initialAddress(): number { return this.colour ? 0x0f63 : 0x04c0; }
  destroy(): void {
    this.disposed = true;
    this.keyboard.reset();
    this.cassette.eject();
    this.audioEnabled = false;
    this.audio.destroy();
  }
}
