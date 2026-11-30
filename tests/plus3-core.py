"""Genuine +3 disk loading, using an externally supplied permitted ROM set.

Pass the directory containing plus3-{0,1,2,3}.rom. Nothing is bundled or uploaded.
The Debian spectrum-roms permission record is described in SPECTRUM-ROM-TESTING.md.
"""
from pathlib import Path
import base64
import json
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
rom_dir = Path(sys.argv[1]).resolve()
roms = []
for index in range(4):
    data = (rom_dir / f"plus3-{index}.rom").read_bytes()
    assert len(data) == 16384
    roms.extend(data)

# Use the actual bundled converter, not a hand-made BASIC payload.
import subprocess
sources = [
    '10 PRINT "BATOCO PLUS3 TEST"\n20 GO TO 20\n',
    '10 PRINT "MULTI EXTENT DISK"\n20 GO TO 20\n' +
    "".join(f'{n} REM {"X" * 180}\n' for n in range(30, 1230, 10)),
]
result = subprocess.run([
    "php", "-r", 'require "batoco-editor/server/conversion.php"; '
    '$sources=json_decode(stream_get_contents(STDIN),true);'
    'echo json_encode(array_map(fn($source)=>editorConvert(["source"=>$source,'
    '"machine"=>"PLUS3","format"=>"dos","filename"=>"proof.bas"]),$sources));'
], cwd=ROOT, input=json.dumps(sources), check=True, capture_output=True, text=True)
programs = json.loads(result.stdout)
assert all(program["ok"] for program in programs), programs
assert programs[1]["bytes"] > 16384, "The second file must exercise CP/M extents"
base = "https://" + os.environ["REPLIT_DEV_DOMAIN"]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page()
    page.goto(base, wait_until="networkidle")
    output = page.evaluate("""async ({roms, programs}) => {
      const {createPendingRunCore} = await import('./assets/emulator/zx84/cores.js');
      const {createPlus3ProgramDisk,preparePlus3Basic} = await import('./assets/plus3-loader.js');
      const results=[];
      for(const [index,program] of programs.entries()) {
      const m = createPendingRunCore('PLUS3');
      m.loadROM(Uint8Array.from(roms));
      m.reset();
      const file = Uint8Array.from(atob(program.data), c=>c.charCodeAt(0));
      const padded=new Uint8Array(file.length+10);padded.fill(255);padded.set(file,5);
      const runFile=preparePlus3Basic(padded.subarray(5,-5));
      if(btoa(String.fromCharCode(...file))!==program.data ||
          new DataView(file.buffer).getUint16(18,true)!==0x8000 ||
          new DataView(runFile.buffer).getUint16(18,true)!==10) {
        throw new Error('Run-only copy/view/autostart changed the download');
      }
      const explicit=file.slice();explicit[18]=20;explicit[19]=0;
      explicit[127]=explicit.subarray(0,127).reduce((a,b)=>a+b,0)&255;
      if(preparePlus3Basic(explicit)[18]!==20)throw new Error('Explicit autostart changed');
      const badChecksum=file.slice();badChecksum[127]^=1;
      const badLength=file.slice();badLength[11]^=1;
      badLength[127]=badLength.subarray(0,127).reduce((a,b)=>a+b,0)&255;
      const badLines=file.slice();badLines[128]=255;badLines[129]=255;
      for(const invalid of [new Uint8Array(),file.slice(0,-1),badChecksum,badLength,badLines]) {
        let rejected=false;try{preparePlus3Basic(invalid);}catch{rejected=true;}
        if(!rejected)throw new Error('Invalid +3DOS file accepted');
      }
      const disk = await createPlus3ProgramDisk(padded.subarray(5,-5));
      const mounted = await m.services.media.mount(disk, 'batoco.dsk', 'a');
      if (!mounted.ok) throw new Error(mounted.message);
      m.armBootTrap('menu');
      // CPU steps, not a mock display. The boot menu's Loader reads the real
      // CP/M disk through the +3's uPD765A controller and ROM.
      for (let i=0; i<1200; i++) m.tick();
      const memory=m.memory.snapshot();
      const expected=index===0?'BATOCO PLUS3 TEST':'MULTI EXTENT DISK';
      for(let col=0;col<expected.length;col++) for(let row=0;row<8;row++) {
        const glyph=roms[3*16384+0x3c00+expected.charCodeAt(col)*8+row];
        if(memory[0x4000+row*256+col]!==glyph)throw new Error('The CPU did not PRINT '+expected);
      }
      // Return a CPU-rendered screen and RAM evidence for the test report.
      const canvas=document.createElement('canvas');
      canvas.width=m.frameWidth;canvas.height=m.frameHeight;
      canvas.id='proofScreen';document.body.replaceChildren(canvas);
      const pixels=m.framePixels();
      canvas.getContext('2d').putImageData(new ImageData(
        new Uint8ClampedArray(pixels.buffer,pixels.byteOffset,pixels.byteLength),
        canvas.width,canvas.height),0,0);
      results.push({model:m.model, pc:m.cpu.pc, frames:m.frameNumber, printed:expected,
        listing:m.services.inspect.basicListing(),
        disk:m.services.disks.drives, bootTrap:m.bootTrapPc,
        bytes:file.length});
      m.destroy();
      }
      return results;
    }""", {"roms": roms, "programs": programs})
    assert all(item["model"] == "zx128kplus3" for item in output)
    assert [item["printed"] for item in output] == ["BATOCO PLUS3 TEST", "MULTI EXTENT DISK"]
    print(json.dumps([{k: v for k, v in item.items() if k != "listing"} for item in output], indent=2))
    screenshot = ROOT / "generated-artifacts/plus3-core-proof.png"
    page.locator("#proofScreen").screenshot(path=str(screenshot))
    print(screenshot)
    browser.close()
