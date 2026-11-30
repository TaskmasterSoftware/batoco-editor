<?php
declare(strict_types=1);
require_once __DIR__.'/emulator-coverage.php';

require_once __DIR__.'/engine.php';

/**
 * The converter remains the authority for machines, tokens and directives.
 * Its token keys are also the editor's sole per-machine completion vocabulary.
 * Presentation names and advertised file containers belong to the editor adapter.
 */
function editorCatalog(): array
{
    $engine = file_get_contents(__DIR__.'/../engine/batoco.php');
    if ($engine === false) {
        throw new RuntimeException('The bundled converter could not be read.');
    }
    $init = new ReflectionFunction('initArrays');
    $lines = explode("\n", $engine);
    $initSource = implode("\n", array_slice($lines, $init->getStartLine() - 1,
        $init->getEndLine() - $init->getStartLine() + 1));
    preg_match_all('/case\s+"([A-Z0-9]+)"\s*:/', $initSource, $matches);
    // These boundaries also provide a deliberately narrow metadata extraction surface.
    $start = strpos($engine, 'switch($TempBuffer)');
    $end = strpos($engine, '//Now remove line from listing', $start ?: 0);
    $preprocessor = substr($engine, $start ?: 0, $end === false ? null : $end - $start);
    preg_match_all('/case\s+"([A-Z][A-Z-]*)"\s*:/', $preprocessor, $directives);
    // Only cases in the outer directive switch, not its character-escape switches.
    $directives = array_values(array_unique(array_filter($directives[1], function ($name) {
        return strlen($name) > 1;
    })));
    $directives = array_map('strtolower', $directives);
    sort($directives);

    $names = [
        'SPECTRUM' => ['ZX Spectrum', 'Sinclair', 'Sinclair BASIC · standard-speed tape'],
        'PLUS3' => ['ZX Spectrum +3', 'Sinclair', 'Sinclair BASIC · +3DOS disk file'],
        'TIMEX' => ['Timex', 'Timex', 'Spectrum-compatible BASIC with Timex extensions'],
        'TC2048' => ['Timex Computer 2048', 'Timex', 'Spectrum-compatible BASIC · TC2048 hardware'],
        'TS1500' => ['Timex Sinclair 1500', 'Timex', 'ZX81 BASIC · built-in 16 KiB RAM'],
        'TK85' => ['Microdigital TK85', 'Microdigital', 'Timex 1500-compatible BASIC · built-in 16 KiB RAM'],
        'TK90' => ['Microdigital TK90X', 'Microdigital', 'Spectrum-compatible BASIC · TK90X hardware'],
        'TK95' => ['Microdigital TK95', 'Microdigital', 'Spectrum-compatible BASIC · TK95 hardware'],
        'ZX81' => ['ZX81', 'Sinclair', 'ZX81 BASIC · P memory image'],
        'ZX80' => ['ZX80', 'Sinclair', 'Integer BASIC · O memory image'],
        'LAMBDA1' => ['Lambda 8300', 'Lambda', 'Lambda BASIC · memory image'],
        'LAMBDA2' => ['Lambda 8300 Colour', 'Lambda', 'Lambda BASIC with colour extensions'],
        'NF300' => ['NF300', 'Lambda', 'Lambda-family BASIC · memory image'],
        'C64' => ['Commodore 64', 'Commodore', 'Commodore BASIC V2 · program and disk files'],
        'VIC20' => ['Commodore VIC-20', 'Commodore', 'Commodore BASIC V2 · PRG or raw bytes · default load address $1001'],
        'PET' => ['Commodore PET', 'Commodore', 'Commodore BASIC 2.0 · PRG or raw bytes · default load address $0401'],
        'CBM' => ['Commodore PET/CBM', 'Commodore', 'Commodore BASIC 4.0 · PRG or raw bytes · default load address $0401'],
        'PLUS4' => ['Commodore Plus/4', 'Commodore', 'Commodore BASIC 3.5 · PRG or raw bytes · default load address $1001'],
        'C128' => ['Commodore 128', 'Commodore', 'Commodore BASIC 7.0 · PRG or raw bytes · text-mode load address $1C01'],
        'NEXT' => ['ZX Spectrum Next', 'Sinclair', 'Experimental converter support'],
        'BBCMODELA' => ['BBC Micro Model A', 'Acorn', 'BBC BASIC I · tokenized program and UEF cassette'],
        'BBCMICRO' => ['BBC Micro Model B', 'Acorn', 'BBC BASIC II · tokenized program and UEF cassette'],
        'BBCMASTER' => ['BBC Master 128', 'Acorn', 'BBC BASIC IV · tokenized program and UEF cassette'],
        'ELECTRON' => ['Acorn Electron', 'Acorn', 'BBC BASIC II · tokenized program and UEF cassette'],
        'ACORNATOM' => ['Acorn Atom', 'Acorn', 'Atom BASIC · memory image and UEF cassette'],
        'MSX1' => ['MSX1', 'MSX', 'MSX BASIC 1.0 · tokenized program and CAS cassette'],
        'MSX2' => ['MSX2', 'MSX', 'MSX BASIC 2.0 · tokenized program and CAS cassette'],
        'ORIC1' => ['Oric-1', 'Oric', 'Oric Extended BASIC 1.0 · TAP or raw program'],
        'ATMOS' => ['Oric Atmos', 'Oric', 'Oric Extended BASIC 1.1 · TAP or raw program'],
        'ATARIBASICA' => ['Atari BASIC Revision A', 'Atari', 'Atari BASIC Rev. A · tokenized program and CAS cassette'],
        'ATARIBASICB' => ['Atari BASIC Revision B', 'Atari', 'Atari BASIC Rev. B · tokenized program and CAS cassette'],
        'ATARIBASICC' => ['Atari BASIC Revision C', 'Atari', 'Atari BASIC Rev. C · tokenized program and CAS cassette'],
        'ATARI400' => ['Atari 400', 'Atari', 'Atari BASIC Rev. A · tokenized program and CAS cassette'],
        'ATARI800' => ['Atari 800', 'Atari', 'Atari BASIC Rev. A · tokenized program and CAS cassette'],
        'ATARI600XL' => ['Atari 600XL', 'Atari', 'Atari BASIC Rev. B · tokenized program and CAS cassette'],
        'ATARI800XL' => ['Atari 800XL', 'Atari', 'Choose BASIC Revision B or C for this Atari 800XL.'],
        'ATARI800XLB' => ['Atari 800XL Revision B', 'Atari', 'Atari BASIC Rev. B · tokenized program and CAS cassette'],
        'ATARI800XLC' => ['Atari 800XL Revision C', 'Atari', 'Atari BASIC Rev. C · tokenized program and CAS cassette'],
        'ATARI65XE' => ['Atari 65XE', 'Atari', 'Atari BASIC Rev. C · tokenized program and CAS cassette'],
        'ATARI130XE' => ['Atari 130XE', 'Atari', 'Atari BASIC Rev. C · tokenized program and CAS cassette'],
        'ATARI800XE' => ['Atari 800XE', 'Atari', 'Atari BASIC Rev. C · tokenized program and CAS cassette'],
        'ATARIXEGS' => ['Atari XEGS', 'Atari', 'Atari BASIC Rev. C · tokenized program and CAS cassette'],
        'CPC464' => ['Amstrad CPC 464', 'Amstrad', 'Locomotive BASIC 1.0 · optional DDI-1 disk interface · AMSDOS, DSK, CDT or WAV'],
        'CPC664' => ['Amstrad CPC 664', 'Amstrad', 'Locomotive BASIC 1.1 · AMSDOS, DSK, CDT or WAV'],
        'CPC6128' => ['Amstrad CPC 6128', 'Amstrad', 'Locomotive BASIC 1.1 · AMSDOS, DSK, CDT or WAV'],
    ];
    $containers = [
        'tap' => 'TAP · Tape image', 'tzx' => 'TZX · Tape archive', 'wav' => 'WAV · Tape audio',
        'p' => 'P · Memory image', 'o' => 'O · Memory image', 'dos' => '+3DOS · Disk file',
        'prg' => 'PRG · Program', 'd64' => 'D64 · Disk image', 'raw' => 'RAW · Headerless bytes',
        'bbc' => 'BBC program + UEF tape · ZIP bundle',
        'atom' => 'Atom BIN + UEF tape · ZIP bundle',
        'msx' => 'MSX BAS + CAS tape · ZIP bundle',
        'atari' => 'Atari BAS + CAS tape · ZIP bundle',
        'bas' => 'AMSDOS · BASIC file', 'dsk' => 'DSK · Disk image', 'cdt' => 'CDT · Cassette image',
    ];
    $machines = [];
    foreach (array_unique($matches[1]) as $id) {
        if (!isset($names[$id])) {
            throw new RuntimeException('A converter machine needs editor container metadata: '.$id);
        }
        $options = (object)['machineType' => $id, 'outputFormat' => 'TAP',
            'outputFilename' => 'out.tap', 'outputTZX' => false];
        $keywords = $characters = $codes = $values = [];
        initArrays($keywords, $characters, $codes, $values, $options);
        $tokens = array_keys($keywords);
        sort($tokens);
        switch ($id) {
            case 'SPECTRUM': case 'TIMEX': case 'TC2048': case 'TK90': case 'TK95':
                $formats = ['tap', 'tzx', 'wav', 'raw']; break;
            case 'TS1500': case 'TK85': $formats = ['p', 'wav']; break;
            case 'C64': $formats = ['prg', 'd64', 'raw']; break;
            case 'VIC20': case 'PET': case 'CBM': case 'PLUS4': case 'C128':
                $formats = ['prg', 'raw']; break;
            case 'PLUS3': case 'NEXT': $formats = ['dos']; break;
            case 'ZX80': $formats = ['o', 'wav']; break;
            case 'BBCMODELA': case 'BBCMICRO': case 'BBCMASTER': case 'ELECTRON':
                $formats = ['bbc']; break;
            case 'ACORNATOM': $formats = ['atom']; break;
            case 'MSX1': case 'MSX2': $formats = ['msx']; break;
            case 'ORIC1': case 'ATMOS': $formats = ['tap', 'raw']; break;
            case 'ATARIBASICA': case 'ATARIBASICB': case 'ATARIBASICC':
            case 'ATARI400': case 'ATARI800': case 'ATARI600XL': case 'ATARI800XL':
            case 'ATARI800XLB': case 'ATARI800XLC': case 'ATARI65XE':
            case 'ATARI130XE': case 'ATARI800XE': case 'ATARIXEGS':
                $formats = $id === 'ATARI800XL' ? [] : ['atari'];
                break;
            case 'CPC464': case 'CPC664': case 'CPC6128':
                $formats = ['bas', 'raw', 'dsk', 'cdt', 'wav']; break;
            default: $formats = ['p', 'wav'];
        }
        $warning = null;
        $runAdapters = [];
        if (in_array($id, ['TK85', 'TK90', 'TK95'], true)) {
            $warning = 'Only the standard compatible BASIC subset is currently tokenized. Microdigital-specific commands and characters are not yet verified; Run remains disabled until exact hardware support is available.';
        } elseif ($id === 'NEXT') {
            $warning = 'Experimental: the bundled converter uses ZX81 token tables for Next. Output is not reliable Next BASIC; use Spectrum or +3 for compatible programs.';
        } elseif ($id === 'ATARI800XL') {
            $warning = 'Choose Atari 800XL Revision B or Revision C; the original target is ambiguous because both BASIC ROM revisions were used.';
        } elseif (in_array($id, ['ZX80', 'ZX81', 'NF300', 'LAMBDA1', 'LAMBDA2'], true)) {
            $warning = 'The converter has known autorun limitations for this machine. Load the output and start it manually.';
        }
        if ($id === 'SPECTRUM') {
            $runAdapters[] = [
                'emulator' => 'jsspeccy3',
                'format' => 'tap',
                'model' => 48,
                'requiresRom' => true,
            ];
        }
        if ($id === 'C64') {
            $runAdapters[] = [
                'emulator' => 'c64js', 'format' => 'prg', 'model' => 'c64',
                'requiresRom' => true,
            ];
        }
        if ($id === 'TIMEX') {
            foreach (['tap', 'tzx', 'wav', 'raw'] as $timexFormat) {
                $runAdapters[] = [
                    'emulator' => 'zx84', 'format' => $timexFormat, 'model' => 'ts2068',
                    'requiresRom' => true,
                ];
            }
        }
        if ($id === 'TC2048') {
            foreach (['tap', 'tzx', 'wav', 'raw'] as $format) {
                $runAdapters[] = [
                    'emulator' => 'zx84', 'format' => $format, 'model' => strtolower($id),
                    'requiresRom' => true,
                ];
            }
        }
        if ($id === 'TS1500') {
            foreach (['p', 'wav'] as $format) {
                $runAdapters[] = [
                    'emulator' => 'zx84', 'format' => $format, 'model' => strtolower($id),
                    'requiresRom' => true,
                ];
            }
        }
        if ($id === 'VIC20') {
            $runAdapters[] = [
                'emulator' => 'zx84', 'format' => 'prg', 'model' => 'vic20',
                'requiresRom' => true,
            ];
        }
        if ($id === 'PLUS4') {
            $runAdapters[] = [
                'emulator' => 'zx84', 'format' => 'prg', 'model' => 'plus4',
                'requiresRom' => true,
            ];
        }
        if ($id === 'PLUS3') {
            $runAdapters[] = [
                'emulator' => 'zx84', 'format' => 'dos', 'model' => 'zx128kplus3',
                'requiresRom' => true,
            ];
        }
        if ($id === 'ZX80') {
            $runAdapters[] = [
                'emulator' => 'zx84', 'format' => 'o', 'model' => 'zx80',
                'requiresRom' => true,
            ];
        }
        if ($id === 'ZX81') {
            $runAdapters[] = [
                'emulator' => 'zx84', 'format' => 'p', 'model' => 'zx81',
                'requiresRom' => true,
            ];
        }
        if ($id === 'LAMBDA1' || $id === 'LAMBDA2') {
            foreach (['p', 'wav'] as $lambdaFormat) {
                $runAdapters[] = [
                    'emulator' => 'zx84', 'format' => $lambdaFormat,
                    'model' => $id === 'LAMBDA2' ? 'lambda8300colour' : 'lambda8300',
                    'requiresRom' => true,
                ];
            }
        }
        if (in_array($id, ['CPC464', 'CPC664', 'CPC6128'], true)) {
            $runAdapters[] = [
                'emulator' => 'zx84', 'format' => 'cdt', 'model' => strtolower($id),
                'requiresRom' => true,
            ];
            if ($id === 'CPC464' || in_array($id, ['CPC664', 'CPC6128'], true)) {
                $runAdapters[] = [
                    'emulator' => 'zx84', 'format' => 'dsk', 'model' => strtolower($id),
                    'requiresRom' => true,
                ];
            }
        }
        if ($id === 'BBCMICRO') {
            // Real BATOCO BASIC II output verified with user-supplied OS 1.2.
            // Model A, Master and Electron are not equivalent hardware.
            $runAdapters[] = [
                'emulator' => 'jsbeeb', 'format' => 'bbc',
                'model' => 'bbc-model-b-os12-basic2', 'requiresRom' => true,
            ];
        }
        if ($id === 'BBCMASTER') {
            // Separately verified Master 128 path: exact MOS/Terminal/BASIC/DFS roles.
            // Model B's firmware-backed result is not used as evidence here.
            $runAdapters[] = [
                'emulator' => 'jsbeeb', 'format' => 'bbc',
                'model' => 'bbc-master128-mos320-basic4', 'requiresRom' => true,
            ];
        }
        if ($id === 'ELECTRON') {
            // Real Electron BASIC II output verified on the separate ElkJS core.
            $runAdapters[] = [
                'emulator' => 'elkjs', 'format' => 'bbc',
                'model' => 'electron-os-basic2', 'requiresRom' => true,
            ];
        }
        $machines[] = [
            'id' => $id, 'name' => $names[$id][0], 'family' => $names[$id][1],
            'description' => $names[$id][2], 'warning' => $warning,
            'subMachine' => $options->subMachine ?? $id, 'keywords' => $tokens,
            'directives' => $directives, 'runAdapters' => $runAdapters,
            'runCoverage' => editorEmulatorCoverage($id),
            'formats' => array_map(function ($format) use ($containers) {
                return ['id' => $format, 'name' => $containers[$format],
                    'extension' => [
                        'dos' => 'bas', 'raw' => 'bin', 'bbc' => 'zip', 'atom' => 'zip',
                        'msx' => 'zip', 'atari' => 'zip',
                    ][$format] ?? $format];
            }, $formats),
            'sample' => $id === 'ZX80'
                ? "10 REM HELLO FROM BATOCO\n20 PRINT \"HELLO, WORLD!\"\n30 GOTO 20\n"
                : "10 REM HELLO FROM BATOCO\n20 PRINT \"HELLO, WORLD!\"\n30 FOR I=1 TO 5\n40 PRINT I\n50 NEXT I\n",
        ];
    }
    return ['version' => VERSION_NUMBER, 'maxSourceBytes' => 65536, 'machines' => $machines];
}
