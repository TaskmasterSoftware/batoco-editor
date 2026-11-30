#!/usr/bin/env python3
"""Apply Batoco's ROM-input and binary-loading API patch to the v3.2 bundle."""
from pathlib import Path
import sys


if len(sys.argv) != 2:
    raise SystemExit("Usage: patch-release.py path/to/jsspeccy.js")

bundle = Path(sys.argv[1])
text = bundle.read_text(encoding="utf-8")

old_rom_loader = (
    'async loadRoms(){await this.loadRom("roms/128-0.rom",8),'
    'await this.loadRom("roms/128-1.rom",9),'
    'await this.loadRom("roms/48.rom",10),'
    'await this.loadRom("roms/pentagon-0.rom",12),'
    'await this.loadRom("roms/trdos.rom",13)}'
)
new_rom_loader = "async loadRoms(){}"
if text.count(old_rom_loader) != 1:
    raise SystemExit("Could not find the expected JSSpeccy 3.2 ROM loader.")
text = text.replace(old_rom_loader, new_rom_loader, 1)

old_api = "setMachine:e=>{a.setMachine(e)},openFileDialog:"
new_api = (
    'setMachine:e=>{a.setMachine(e)},'
    'loadRomData:e=>{const t=e instanceof Uint8Array?e:new Uint8Array(e);'
    'if(t.byteLength!==16384)throw new Error("The ZX Spectrum 48K ROM file must be exactly 16 KiB.");'
    'a.worker.postMessage({message:"loadMemory",data:t,page:10})},'
    'openTAPFile:e=>a.openTAPFile(e),start:()=>a.start(),openFileDialog:'
)
if text.count(old_api) != 1:
    raise SystemExit("Could not find the expected JSSpeccy 3.2 public API.")
text = text.replace(old_api, new_api, 1)
bundle.write_text(text, encoding="utf-8")
