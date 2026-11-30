const sharedGuidance = [
  {
    heading: "Use the converter vocabulary",
    paragraphs: [
      "The Keywords and Directives list beside the build settings comes from the active BATOCO converter. It shows spellings that the converter recognizes, not every feature supported by the original computer."
    ]
  },
  {
    heading: "Keep your source in view",
    paragraphs: [
      "Changing the selected computer changes the reference notes and build options only. It does not replace or rewrite the source in the editor."
    ]
  }
];

const documents = {
  SPECTRUM: {
    title: "ZX Spectrum BASIC notes",
    summary: "Original editor notes for the Sinclair ZX Spectrum target.",
    example: {
      source: '10 PRINT "SPECTRUM READY"\n20 PRINT "PRESS RUN"\n',
      format: "tap",
      instructions: "Copy this into the editor, select ZX Spectrum and TAP, then click Build & download."
    },
    manual: {
      label: "Read the full ZX Spectrum BASIC manual (HTML)",
      href: "assets/manuals/zx-spectrum-basic.html",
      rights: "Freely distributable with its permission notice retained.",
      source: "https://worldofspectrum.org/ZXBasicManual/"
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "This target uses Sinclair BASIC for the ZX Spectrum. The converter's accepted token spellings are listed in Language reference; use those spellings when preparing a program for conversion."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: ["The editor offers TAP, TZX, WAV, and raw program-byte output for this target."]
      },
      ...sharedGuidance
    ]
  },
  PLUS3: {
    title: "ZX Spectrum +3 BASIC notes",
    summary: "Original editor notes for the Spectrum +3 target.",
    example: {
      source: '10 PRINT "+3 READY"\n20 PRINT "DISK BUILD"\n',
      format: "dos",
      instructions: "Copy this into the editor, select ZX Spectrum +3 and +3DOS, then click Build & download."
    },
    manual: {
      label: "Read the full ZX Spectrum +3 manual (HTML)",
      href: "assets/manuals/zx-spectrum-plus3-manual.html",
      rights: "Amstrad permission to copy and distribute the text is recorded in the source notice.",
      source: "https://worldofspectrum.org/ZXSpectrum128+3Manual/originalreadme.txt"
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "The +3 target uses the Spectrum BASIC token vocabulary exposed by BATOCO. The +3DOS build option creates a disk-file output; it does not emulate the +3 or verify disk hardware."
        ]
      },
      {
        heading: "Build format",
        paragraphs: ["The editor offers +3DOS output for this target."]
      },
      ...sharedGuidance
    ]
  },
  TIMEX: {
    title: "Timex BASIC notes",
    summary: "Original editor notes for the Timex target.",
    example: {
      source: '10 PRINT "TIMEX READY"\n20 PRINT "TAPE BUILD"\n',
      format: "tap",
      instructions: "Copy this into the editor, select Timex and TAP, then click Build & download."
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "This target uses Spectrum-compatible BASIC with Timex extensions. The converter vocabulary includes the Timex-specific tokens it knows how to encode."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: ["The editor offers TAP, TZX, WAV, and raw program-byte output for this target."]
      },
      ...sharedGuidance
    ]
  },
  ZX81: {
    title: "ZX81 BASIC notes",
    summary: "Original editor notes for the Sinclair ZX81 target.",
    example: {
      source: '10 PRINT "ZX81 READY"\n20 PRINT "LOAD THEN RUN"\n',
      format: "p",
      instructions: "Copy this into the editor, select ZX81 and P memory image, then click Build & download. Load the image and start the program manually."
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "The ZX81 uses its own BASIC token set and memory-image format. The converter can create a P image or WAV output. Its autorun behavior has known limitations, so load the output and start the program manually."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: ["The editor offers P memory-image and WAV output for this target."]
      },
      ...sharedGuidance
    ]
  },
  ZX80: {
    title: "ZX80 BASIC notes",
    summary: "Original editor notes for the Sinclair ZX80 target.",
    example: {
      source: '10 PRINT "ZX80 READY"\n20 PRINT "LOAD THEN RUN"\n',
      format: "o",
      instructions: "Copy this into the editor, select ZX80 and O memory image, then click Build & download. Load the image and start the program manually."
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "The ZX80 target uses Integer BASIC and an O memory image. Its vocabulary differs from later Sinclair BASIC. The converter has known autorun limitations; load the output and start it manually."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: ["The editor offers O memory-image and WAV output for this target."]
      },
      ...sharedGuidance
    ]
  },
  LAMBDA1: {
    title: "Lambda 8300 BASIC notes",
    summary: "Original editor notes for the Lambda 8300 target.",
    example: {
      source: '10 PRINT "LAMBDA READY"\n20 PRINT "LOAD THEN RUN"\n',
      format: "p",
      instructions: "Copy this into the editor, select Lambda 8300 and P memory image, then click Build & download. Load the image and start the program manually."
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "This target uses the Lambda BASIC vocabulary supplied by the converter. Its machine-token set is related to the Lambda colour model but does not include every colour extension."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: ["The editor offers P memory-image and WAV output for this target. The converter has known autorun limitations; load the output and start it manually."]
      },
      ...sharedGuidance
    ]
  },
  LAMBDA2: {
    title: "Lambda 8300 Colour BASIC notes",
    summary: "Original editor notes for the Lambda 8300 Colour target.",
    example: {
      source: '10 PRINT "COLOUR READY"\n20 PRINT "LOAD THEN RUN"\n',
      format: "p",
      instructions: "Copy this into the editor, select Lambda 8300 Colour and P memory image, then click Build & download. Load the image and start the program manually."
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "This target uses the Lambda BASIC vocabulary with the colour tokens that BATOCO includes for this model."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: ["The editor offers P memory-image and WAV output for this target. The converter has known autorun limitations; load the output and start it manually."]
      },
      ...sharedGuidance
    ]
  },
  NF300: {
    title: "NF300 BASIC notes",
    summary: "Original editor notes for the NF300 target.",
    example: {
      source: '10 PRINT "NF300 READY"\n20 PRINT "LOAD THEN RUN"\n',
      format: "p",
      instructions: "Copy this into the editor, select NF300 and P memory image, then click Build & download. Load the image and start the program manually."
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "This target uses the Lambda-family BASIC token set exposed by BATOCO, including the NF300-specific vocabulary the converter recognizes."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: ["The editor offers P memory-image and WAV output for this target. The converter has known autorun limitations; load the output and start it manually."]
      },
      ...sharedGuidance
    ]
  },
  C64: {
    title: "Commodore 64 BASIC V2 notes",
    summary: "Original editor notes for the Commodore 64 target.",
    example: {
      source: '10 PRINT "C64 READY"\n20 PRINT "PRG BUILD"\n',
      format: "prg",
      instructions: "Copy this into the editor, select Commodore 64 and PRG, then click Build & download."
    },
    sections: [
      {
        heading: "Dialect",
        paragraphs: [
          "This target uses Commodore BASIC V2. Its vocabulary and token encoding differ from Sinclair BASIC; choose the C64 target before building."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: [
          "The editor offers PRG, D64, and raw program-byte output for this target. D64 builds can use separate program and disk names; the disk image is C64-only."
        ]
      },
      {
        heading: "Text case",
        paragraphs: [
          "The Commodore lowercase option uses the unshifted character mapping for lowercase text, as used by petcat-style BASIC source."
        ]
      },
      ...sharedGuidance
    ]
  },
  VIC20: {
    title: "Commodore VIC-20 BASIC notes",
    summary: "Original editor notes for the VIC-20 target.",
    example: {
      source: '10 PRINT "VIC-20 READY"\n20 PRINT "PRG BUILD"\n',
      format: "prg",
      instructions: "Copy this into the editor, select VIC-20 and PRG, then click Build & download."
    },
    sections: [
      {
        heading: "Dialect and load address",
        paragraphs: [
          "This target uses Commodore BASIC V2. A PRG includes the converter's default $1001 load address for an unexpanded VIC-20; choose raw output to omit the address."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: [
          "The editor offers PRG and raw program-byte output. The Commodore lowercase option is available for lowercase source text."
        ]
      },
      ...sharedGuidance
    ]
  },
  PET: {
    title: "Commodore PET BASIC 2.0 notes",
    summary: "Original editor notes for the PET BASIC 2.0 target.",
    example: {
      source: '10 PRINT "PET READY"\n20 PRINT "PRG BUILD"\n',
      format: "prg",
      instructions: "Copy this into the editor, select PET BASIC 2.0 and PRG, then click Build & download."
    },
    sections: [
      {
        heading: "Choose the matching dialect",
        paragraphs: [
          "This target uses Commodore BASIC 2.0 with a default $0401 PRG load address. For PET/CBM BASIC 4.0, select the separate CBM target."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: [
          "The editor offers PRG and raw program-byte output. Raw output omits the load address."
        ]
      },
      ...sharedGuidance
    ]
  },
  CBM: {
    title: "Commodore PET/CBM BASIC 4.0 notes",
    summary: "Original editor notes for the BASIC 4.0 target.",
    example: {
      source: '10 PRINT "CBM READY"\n20 PRINT "PRG BUILD"\n',
      format: "prg",
      instructions: "Copy this into the editor, select PET/CBM BASIC 4.0 and PRG, then click Build & download."
    },
    sections: [
      {
        heading: "Choose the matching dialect",
        paragraphs: [
          "This target uses Commodore BASIC 4.0 with a default $0401 PRG load address. For PET BASIC 2.0, select the separate PET target."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: [
          "The editor offers PRG and raw program-byte output. Its vocabulary includes BASIC 4.0 commands such as DLOAD where recognized by the converter."
        ]
      },
      ...sharedGuidance
    ]
  },
  PLUS4: {
    title: "Commodore Plus/4 BASIC 3.5 notes",
    summary: "Original editor notes for the Commodore Plus/4 target.",
    example: {
      source: '10 PRINT "PLUS/4 READY"\n20 PRINT "PRG BUILD"\n',
      format: "prg",
      instructions: "Copy this into the editor, select Plus/4 and PRG, then click Build & download."
    },
    sections: [
      {
        heading: "Dialect and load address",
        paragraphs: [
          "This target uses Commodore BASIC 3.5 and a default $1001 PRG load address. Select raw output to omit the load address."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: [
          "The editor offers PRG and raw program-byte output. The token list reflects the Plus/4-specific vocabulary supplied by BATOCO."
        ]
      },
      ...sharedGuidance
    ]
  },
  C128: {
    title: "Commodore 128 BASIC 7.0 notes",
    summary: "Original editor notes for the Commodore 128 target.",
    example: {
      source: '10 PRINT "C128 READY"\n20 PRINT "PRG BUILD"\n',
      format: "prg",
      instructions: "Copy this into the editor, select Commodore 128 and PRG, then click Build & download."
    },
    sections: [
      {
        heading: "Dialect and load address",
        paragraphs: [
          "This target uses Commodore BASIC 7.0. The converter uses $1C01 for a standard text-mode PRG; it does not select or verify a particular 40- or 80-column environment."
        ]
      },
      {
        heading: "Build formats",
        paragraphs: [
          "The editor offers PRG and raw program-byte output. The vocabulary includes recognized BASIC 7.0 single- and two-byte tokens."
        ]
      },
      ...sharedGuidance
    ]
  },
  NEXT: {
    title: "ZX Spectrum Next BASIC notes",
    summary: "Original editor notes for the experimental Spectrum Next target.",
    example: {
      source: '10 PRINT "NEXT TEST"\n20 PRINT "EXPERIMENTAL BUILD"\n',
      format: "dos",
      instructions: "Copy this into the editor, select Spectrum Next and +3DOS, then click Build & download. This only tests the experimental converter path; it is not reliable Next BASIC output."
    },
    sections: [
      {
        heading: "Experimental support",
        paragraphs: [
          "BATOCO currently uses ZX81 token tables for this target, so output is not reliable Spectrum Next BASIC. Use Spectrum or +3 for compatible programs unless you are specifically testing the experimental path."
        ]
      },
      {
        heading: "Build format",
        paragraphs: ["The editor offers +3DOS output for this target."]
      },
      ...sharedGuidance
    ]
  }
};

export function getReferenceDocument(machineId, machine = null) {
  if (documents[machineId]) return documents[machineId];
  if (!machine || machine.id !== machineId) return null;
  const formats = Array.isArray(machine.formats) ? machine.formats : [];
  const format = formats[0];
  return {
    title: `${machine.name} BASIC notes`,
    summary: machine.description || `BATOCO converter notes for ${machine.name}.`,
    example: format ? {
      source: machine.sample || '10 PRINT "READY"\n',
      format: format.id,
      instructions: `Copy this sample, select ${machine.name} and ${format.name}, then click Build & download.`
    } : null,
    sections: [
      {
        heading: "Dialect and support",
        paragraphs: [machine.description || `BATOCO includes converter support for ${machine.name}.`]
      },
      {
        heading: "Build formats",
        paragraphs: [formats.length
          ? `The editor offers ${formats.map(item => item.name).join(", ")} for this target.`
          : (machine.warning || "This machine is listed for reference, but no build format is currently available.")]
      },
      ...sharedGuidance
    ]
  };
}
