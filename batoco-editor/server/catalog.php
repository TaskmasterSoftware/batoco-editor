<?php
declare(strict_types=1);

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
    ];
    $containers = [
        'tap' => 'TAP · Tape image', 'tzx' => 'TZX · Tape archive', 'wav' => 'WAV · Tape audio',
        'p' => 'P · Memory image', 'o' => 'O · Memory image', 'dos' => '+3DOS · Disk file',
        'prg' => 'PRG · Program', 'd64' => 'D64 · Disk image', 'raw' => 'RAW · Headerless bytes',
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
            case 'SPECTRUM': case 'TIMEX': $formats = ['tap', 'tzx', 'wav', 'raw']; break;
            case 'C64': $formats = ['prg', 'd64', 'raw']; break;
            case 'VIC20': case 'PET': case 'CBM': case 'PLUS4': case 'C128':
                $formats = ['prg', 'raw']; break;
            case 'PLUS3': case 'NEXT': $formats = ['dos']; break;
            case 'ZX80': $formats = ['o', 'wav']; break;
            default: $formats = ['p', 'wav'];
        }
        $warning = null;
        $runAdapters = [];
        if ($id === 'NEXT') {
            $warning = 'Experimental: the bundled converter uses ZX81 token tables for Next. Output is not reliable Next BASIC; use Spectrum or +3 for compatible programs.';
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
        $machines[] = [
            'id' => $id, 'name' => $names[$id][0], 'family' => $names[$id][1],
            'description' => $names[$id][2], 'warning' => $warning, 'keywords' => $tokens,
            'directives' => $directives, 'runAdapters' => $runAdapters,
            'formats' => array_map(function ($format) use ($containers) {
                return ['id' => $format, 'name' => $containers[$format],
                    'extension' => ['dos' => 'bas', 'raw' => 'bin'][$format] ?? $format];
            }, $formats),
            'sample' => $id === 'ZX80'
                ? "10 REM HELLO FROM BATOCO\n20 PRINT \"HELLO, WORLD!\"\n30 GOTO 20\n"
                : "10 REM HELLO FROM BATOCO\n20 PRINT \"HELLO, WORLD!\"\n30 FOR I=1 TO 5\n40 PRINT I\n50 NEXT I\n",
        ];
    }
    return ['version' => VERSION_NUMBER, 'maxSourceBytes' => 65536, 'machines' => $machines];
}
