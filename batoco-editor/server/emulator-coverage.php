<?php
declare(strict_types=1);
/** Accurate user-facing coverage. Core availability alone never enables Run. */
function editorEmulatorCoverage(string $id): array
{
    $coverage = [
        'BBCMICRO' => [6, 'available', 'BBC BASIC II Run is verified on the exact 32 KiB Model B with separate user OS 1.2 and BASIC II ROMs. Native .bbc loads at $1900; paired .bbc/.uef downloads are unchanged. No UEF playback, disk access or sound.'],
        'BBCMODELA' => [6, 'blocked', 'Model A Run requires its own exact 16 KiB hardware model, BASIC I firmware and real execution test; Model B results are not evidence for Model A.'],
        'BBCMASTER' => [6, 'available', 'BBC Master 128 Run uses the exact CMOS 65C12 model and separate user-supplied MOS 3.20, Terminal slot F, BASIC IV slot C and DFS slot 9. Generated and user-selected UEF cassettes mount through jsbeeb and CHAIN \"\" is typed. The separate DFS disk action reads user-provided SSD/DSD images, lists catalogue files and types CHAIN for the selected entry. The BASIC IV EDIT line-editor regression requires permitted ROMs; disk execution is covered by synthetic offline tests only. Paired .bbc/.uef downloads are unchanged. No sound or disk writing.'],
        'ELECTRON' => [6, 'available', 'Verified with separately supplied Electron OS and BASIC II ROMs on the distinct Electron core. Run types CHAIN "" and loads the generated UEF through cassette data and carrier chunks; real BATOCO BASIC output, keyboard input, screen mode and RAM contention pass. The real-ROM test now covers FE06/FE07 tone output, frequency, mute and cleanup. Sound starts from Run. Paired .bbc/.uef downloads are unchanged. No disk access.'],
        'SPECTRUM' => [0, 'available', '48K TAP Run is enabled. Other Spectrum output formats remain download-only.'],
        'C64' => [1, 'available', 'BASIC PRG Run is enabled using three separate user ROMs. No SID audio or disk-drive support.'],
        'VIC20' => [1, 'available', 'Unexpanded VIC-20 BASIC PRG Run is verified at $1001 below $1E00 with separate user-provided BASIC, KERNAL and character ROMs. PRG only; raw output remains download-only.'],
        'PET' => [1, 'blocked', 'PET BASIC 2 Run is disabled: no offline core with established redistribution terms and no permitted, matching firmware-backed test are in place.'],
        'CBM' => [1, 'blocked', 'PET/CBM BASIC 4 Run is disabled: no offline core with established redistribution terms and no permitted, matching firmware-backed test are in place.'],
        'PLUS4' => [1, 'available', 'Plus/4 BASIC 3.5 PRG Run is verified at $1001 on the exact Plus/4 core with four separate user-provided ROM roles. Raw output remains download-only.'],
        'C128' => [1, 'prepared', 'The native C128 core, six-ROM storage, $1C01 BASIC 7 PRG preparation and isolated runner are included. Firmware-backed C128-mode execution is not verified; Run is disabled.'],
        'ZX80' => [2, 'available', 'ZX80 .o Run is verified with the matching 4 KiB ROM, a 16 KiB RAM pack and the native RUN keyboard command. Other ZX80 formats remain download-only.'],
        'ZX81' => [2, 'available', 'ZX81 .p Run is verified with the matching 8 KiB ROM, a 16 KiB RAM pack and the native RUN keyboard command. Other ZX81 formats remain download-only.'],
        'TIMEX' => [3, 'available', 'TS2068/TC2068 TAP/TZX/WAV/raw Run uses the exact 2068 core with PAL or NTSC timing and separate user-supplied 16 KiB HOME and 8 KiB EXROM roles. A combined 24 KiB HOME-then-EXROM image can be uploaded at the HOME prompt. TAP/TZX and generated WAV use the ROM cassette path; raw BASIC bytes are wrapped in a temporary Run-only TAP header. Calculated BASIC output and one AY tone sequence are verified with a permitted TS2068 ROM. Sound is off until explicitly enabled. A separate TC2068 ROM and every Timex sound feature are not verified.'],
        'TC2048' => [3, 'available', 'Verified with the user-supplied 16 KiB TC2048 ROM on the exact TC2048/SCLD core. TAP/TZX, generated WAV and raw BASIC output use its own ROM cassette path; raw bytes are wrapped in a temporary Run-only TAP header. Calculated BASIC output was confirmed. No game-compatibility or sound claim. Never use this ROM for TS2068/TC2068.'],
        'TS1500' => [3, 'available', 'Verified with the user-supplied 8 KiB TS1500 ROM on the exact ZX81-family TS1500 model with built-in 16 KiB RAM. Native .p and generated ZX81-style WAV cassette output load through the model profile and produce calculated BASIC output. Other Timex Sinclair models are separate targets.'],
        'TK85' => [3, 'blocked', 'The supplied 10 KiB TK85 image executed a generated BASIC calculation on a related TS1500 core, but that core truncates the extra 2 KiB and does not represent exact TK85 hardware. Run is disabled pending the correct ROM mapping, hardware profile and converter-extension checks. Standard ZX81-compatible P/WAV downloads and separate ROM storage are available.'],
        'TK90' => [3, 'blocked', 'The supplied 16 KiB TK90X ROM executed a generated BASIC calculation on a related 48K Spectrum core. Exact TK90X timing, ULA and BASIC extensions remain unverified, so Run is disabled. Standard Spectrum-compatible downloads and separate ROM storage are available.'],
        'TK95' => [3, 'blocked', 'The supplied 16 KiB TK95 ROM executed a generated BASIC calculation on a related 48K Spectrum core. Exact TK95 timing, ULA and BASIC extensions remain unverified, so Run is disabled. Standard Spectrum-compatible downloads and separate ROM storage are available.'],
        'LAMBDA1' => [3, 'available', 'Monochrome Lambda 8300 native .p and WAV Run are verified with separate user-supplied 8 KiB BASIC and 512-byte character ROMs and 16 KiB RAM. WAV plays through the actual ROM LOAD routine. The native speaker toggle supports keyboard BEEP/NOBEEP clicks and SOUND/MUSIC notes. Audio is off until explicitly enabled; volume and mute are provided. Cassette recording and tape-monitor audio are not implemented.'],
        'LAMBDA2' => [3, 'available', 'Lambda 8300 Colour native .p and WAV Run are verified with separate user-supplied 8 KiB colour BASIC and 512-byte character ROMs and 16 KiB RAM. Native speaker toggle supports keyboard BEEP/NOBEEP clicks and SOUND/MUSIC notes. Audio is off until explicitly enabled; volume and mute are provided. INK, PAPER and BORDER, all eight RGB colours, calculated output, loops and keyboard INPUT are verified. Conventional RGB palette, not analogue colour calibration. Cassette recording and tape-monitor audio are not implemented.'],
        'NF300' => [3, 'prepared', 'Separate NF300 ROM storage and a .p loading scaffold are prepared on the ZX81 CPU/display core only. Its exact hardware and READ/DATA/RESTORE behavior remain unverified; Run is disabled.'],
        'PLUS3' => [4, 'available', 'Verified +3DOS BASIC disk loading and execution on the exact Spectrum +3 model using four user-provided 16 KiB ROM pages. No sound in this integration.'],
        'NEXT' => [4, 'blocked', 'The bundled converter currently uses ZX81 tokens for NEXT. A valid Next BASIC output path is required before emulator integration.'],
        'CPC464' => [6, 'available', 'CPC464 BASIC 1.0 CDT Run is verified on the exact 64 KiB machine. DSK Run is also verified with the optional DDI-1 selected and a separate user-supplied AMSDOS ROM; without DDI-1, the machine remains cassette-only. AY sound is off until enabled and can be muted in the runner. AMSDOS, raw and WAV remain download-only.'],
        'CPC664' => [5, 'available', 'CPC664 BASIC 1.1 CDT and DSK Run are verified on the exact 64 KiB disk model using separate user OS, BASIC and AMSDOS ROMs. AY sound is off until enabled and can be muted in the runner. DSK uses the built-in AMSDOS and FDC. AMSDOS files, raw and WAV remain download-only.'],
        'CPC6128' => [5, 'available', 'CPC6128 BASIC 1.1 CDT and DSK Run are verified on the exact 128 KiB disk model using separate user OS, BASIC and AMSDOS ROMs. AY sound is off until enabled and can be muted in the runner. DSK uses the built-in AMSDOS and FDC. AMSDOS files, raw and WAV remain download-only.'],
    ];
    if (!isset($coverage[$id])) {
        return [
            'phase' => 5,
            'status' => 'blocked',
            'reason' => 'Build and download are supported; Run remains disabled until a matching offline emulator and firmware-backed test are verified.',
        ];
    }
    [$phase, $status, $reason] = $coverage[$id];
    return ['phase' => $phase, 'status' => $status, 'reason' => $reason];
}
