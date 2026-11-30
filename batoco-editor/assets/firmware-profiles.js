export const spectrumFirmware = [
  { role: "spectrum48", key: "rom", title: "Spectrum 48K ROM", bytes: 16384 }
];
export const c64Firmware = [
  { role: "c64basic", key: "basic", title: "C64 BASIC ROM", bytes: 8192 },
  { role: "c64kernal", key: "kernal", title: "C64 KERNAL ROM", bytes: 8192 },
  { role: "c64characters", key: "characters", title: "C64 character ROM", bytes: 4096 }
];
export const vic20Firmware = [
  { role: "vic20basic", key: "basic", title: "VIC-20 BASIC ROM", bytes: 8192 },
  { role: "vic20kernal", key: "kernal", title: "VIC-20 PAL KERNAL ROM", bytes: 8192 },
  { role: "vic20characters", key: "characters", title: "VIC-20 character ROM", bytes: 4096 }
];
export const plus4Firmware = [
  { role: "plus4kernal", key: "kernal", title: "Plus/4 PAL KERNAL ROM", bytes: 16384 },
  { role: "plus4basic", key: "basic", title: "Plus/4 BASIC 3.5 ROM", bytes: 16384 },
  { role: "plus4functionlow", key: "functionLow", title: "Plus/4 3-plus-1 low ROM", bytes: 16384 },
  { role: "plus4functionhigh", key: "functionHigh", title: "Plus/4 3-plus-1 high ROM", bytes: 16384 }
];
export const c128Firmware = [
  { role: "c128basiclow", key: "basicLow", title: "C128 BASIC 7 low ROM", bytes: 16384 },
  { role: "c128basichigh", key: "basicHigh", title: "C128 BASIC 7 high ROM", bytes: 16384 },
  { role: "c128kernal", key: "kernal", title: "C128 PAL system/KERNAL ROM", bytes: 16384 },
  { role: "c128characters", key: "characters", title: "C128 character ROM", bytes: 8192 },
  { role: "c128c64basic", key: "c64basic", title: "C128 C64-mode BASIC ROM", bytes: 8192 },
  { role: "c128c64kernal", key: "c64kernal", title: "C128 C64-mode KERNAL ROM", bytes: 8192 }
];
export const zx80Firmware = [
  { role: "zx80", key: "rom", title: "ZX80 4K BASIC ROM", bytes: 4096 }
];
export const zx81Firmware = [
  { role: "zx81", key: "rom", title: "ZX81 8K BASIC ROM", bytes: 8192 }
];
export const plus3Firmware = [
  { role: "plus3editor", key: "editor", title: "Spectrum +3 ROM 0 — 128K editor", bytes: 16384 },
  { role: "plus3syntax", key: "syntax", title: "Spectrum +3 ROM 1 — syntax checker", bytes: 16384 },
  { role: "plus3dos", key: "dos", title: "Spectrum +3 ROM 2 — +3DOS", bytes: 16384 },
  { role: "plus3basic", key: "basic", title: "Spectrum +3 ROM 3 — 48K BASIC", bytes: 16384 }
];
export const timex2068Firmware = [
  { role: "timex2068home", key: "home", title: "TS2068/TC2068 HOME ROM", bytes: 16384 },
  { role: "timex2068exrom", key: "exrom", title: "TS2068/TC2068 EXROM", bytes: 8192 }
];
export const tc2048Firmware = [
  { role: "tc2048", key: "rom", title: "TC2048 16 KiB ROM", bytes: 16384 }
];
export const ts1500Firmware = [
  { role: "ts1500", key: "rom", title: "TS1500 8 KiB ROM", bytes: 8192 }
];
export const tk85Firmware = [
  { role: "tk85", key: "rom", title: "TK85 10 KiB ROM image", bytes: 10240 }
];
export const tk90Firmware = [
  { role: "tk90", key: "rom", title: "TK90X 16 KiB ROM", bytes: 16384 }
];
export const tk95Firmware = [
  { role: "tk95", key: "rom", title: "TK95 16 KiB ROM", bytes: 16384 }
];
export const lambda1Firmware = [
  { role: "lambda1", key: "rom", title: "Lambda 8300 BASIC ROM", bytes: 8192 },
  { role: "lambda1characters", key: "characters", title: "Lambda 8300 character ROM (512 bytes)", bytes: 512 }
];
export const lambda2Firmware = [
  { role: "lambda2", key: "rom", title: "Lambda 8300 Colour BASIC ROM", bytes: 8192 },
  { role: "lambda2characters", key: "characters", title: "Lambda 8300 Colour character ROM (512 bytes)", bytes: 512 }
];
export const nf300Firmware = [
  { role: "nf300", key: "rom", title: "NF300 BASIC ROM", bytes: 8192 }
];
// Never share a role between CPC models, even for same-size BASIC 1.1 ROMs.
export const cpcFirmware = Object.fromEntries(["CPC464", "CPC664", "CPC6128"].map(id => [
  id, [
    { role: `${id.toLowerCase()}os`, key: "os", title: `${id} OS ROM`, bytes: 16384 },
    { role: `${id.toLowerCase()}basic`, key: "basic", title: `${id} BASIC ${id === "CPC464" ? "1.0" : "1.1"} ROM`, bytes: 16384 },
    ...(id === "CPC464" ? [] : [
      { role: `${id.toLowerCase()}amsdos`, key: "amsdos", title: `${id} AMSDOS ROM`, bytes: 16384 }
    ])
  ]
]));
export const cpc464Ddi1Firmware = [
  ...cpcFirmware.CPC464,
  { role: "cpc464amsdos", key: "amsdos", title: "CPC464 DDI-1 AMSDOS ROM", bytes: 16384 }
];
export const bbcModelBFirmware = [
  { role: "bbcbos12", key: "os", title: "BBC Model B OS 1.2 ROM", bytes: 16384 },
  { role: "bbcbbasic2", key: "basic", title: "BBC Model B BASIC II ROM", bytes: 16384 }
];
export const bbcMasterFirmware = [
  { role: "bbcmastermos320", key: "mos", title: "BBC Master 128 MOS 3.20 ROM", bytes: 16384 },
  { role: "bbcmasterterminal", key: "terminal", title: "BBC Master Terminal ROM — slot F", bytes: 16384 },
  { role: "bbcmasterbasic4", key: "basic", title: "BBC Master BASIC IV ROM — slot C", bytes: 16384 },
  { role: "bbcmasterdfs", key: "dfs", title: "BBC Master 1770 DFS ROM — slot 9", bytes: 16384 }
];
export const electronFirmware = [
  { role: "electronos", key: "os", title: "Acorn Electron OS ROM", bytes: 16384 },
  { role: "electronbasic2", key: "basic", title: "Acorn Electron BASIC II ROM", bytes: 16384 }
];
export const firmwareProfiles = {
  BBCMICRO: bbcModelBFirmware,
  BBCMASTER: bbcMasterFirmware,
  ELECTRON: electronFirmware,
  ...cpcFirmware,
  SPECTRUM: spectrumFirmware,
  C64: c64Firmware,
  VIC20: vic20Firmware,
  PLUS4: plus4Firmware,
  C128: c128Firmware,
  ZX80: zx80Firmware,
  ZX81: zx81Firmware,
  PLUS3: plus3Firmware,
  TIMEX: timex2068Firmware,
  TC2048: tc2048Firmware,
  TS1500: ts1500Firmware,
  TK85: tk85Firmware,
  TK90: tk90Firmware,
  TK95: tk95Firmware,
  LAMBDA1: lambda1Firmware,
  LAMBDA2: lambda2Firmware,
  NF300: nf300Firmware
};
