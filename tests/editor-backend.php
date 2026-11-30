<?php
declare(strict_types=1);

ob_start();
require_once dirname(__DIR__).'/batoco-editor/server/conversion.php';
require_once dirname(__DIR__).'/batoco-editor/server/roms.php';
$bootstrapOutput = ob_get_clean();
$checks = 0;
function check(bool $condition, string $message): void {
    global $checks;
    if (!$condition) throw new RuntimeException($message);
    $checks++;
}
function build(string $source, string $machine = 'SPECTRUM', string $format = 'tap', array $extra = []): array {
    return editorConvert(array_merge(['source' => $source, 'machine' => $machine,
        'format' => $format, 'filename' => 'hello.bas'], $extra));
}
function fails(callable $operation, string $message): void {
    try { $operation(); } catch (Throwable $error) {
        check(true, $message);
        return;
    }
    throw new RuntimeException($message);
}
function littleWord(string $bytes, int $offset): int {
    return ord($bytes[$offset]) | (ord($bytes[$offset + 1]) << 8);
}
function tapBlocks(string $binary): array {
    $blocks = [];
    $cursor = 0;
    while ($cursor < strlen($binary)) {
        check($cursor + 2 <= strlen($binary), 'TAP length field missing');
        $length = littleWord($binary, $cursor);
        $cursor += 2;
        $block = substr($binary, $cursor, $length);
        check(strlen($block) === $length, 'TAP block length mismatch');
        $xor = 0;
        foreach (unpack('C*', $block) as $byte) $xor ^= $byte;
        check($xor === 0, 'TAP checksum mismatch');
        $blocks[] = $block;
        $cursor += $length;
    }
    return $blocks;
}

foreach (["10 ON ERR GO TO 100\n100 STOP\n", "10 on err reset: PRINT 1\n"] as $timexSource) {
    $timexBuild = build($timexSource, 'TIMEX');
    $timexBlocks = tapBlocks(base64_decode($timexBuild['data']));
    $timexProgram = substr($timexBlocks[1], 1, -1);
    check(ord($timexProgram[4]) === 123, 'Timex ON ERR was not emitted as its native token');
    check(strpos($timexProgram, 'ON') === false && strpos($timexProgram, 'ERR') === false,
        'Timex ON ERR leaked literal text after its token');
}

$before = glob(sys_get_temp_dir().'/batoco-editor-*') ?: [];
check($bootstrapOutput === '', 'Loading the library executed conversion or emitted output');
$catalog = editorCatalog();
check(count($catalog['machines']) === 45, 'Expected all forty-five machines in the updated converter');
$machineIds = array_column($catalog['machines'], 'id');
foreach (['VIC20', 'PET', 'CBM', 'PLUS4', 'C128', 'TC2048', 'TS1500', 'TK85', 'TK90', 'TK95'] as $newMachine) {
    check(in_array($newMachine, $machineIds, true), 'Missing new machine '.$newMachine);
}
foreach ([
    'TC2048' => 'tap', 'TS1500' => 'p', 'TK85' => 'p', 'TK90' => 'tap', 'TK95' => 'tap',
] as $target => $format) {
    $model = array_values(array_filter($catalog['machines'], fn($machine) => $machine['id'] === $target))[0];
    $verified = in_array($target, ['TC2048', 'TS1500'], true);
    check($model['runCoverage']['status'] === ($verified ? 'available' : 'blocked'),
        $target.' coverage must distinguish exact models from unverified clone scaffolds');
    check(count($model['runAdapters']) === ($target === 'TC2048' ? 4 : ($target === 'TS1500' ? 2 : 0)),
        $target.' has an incorrect set of verified Run formats');
    $built = build("10 LET A=6*7\n20 PRINT A\n30 STOP\n", $target, $format);
    check(!empty($built['ok']) && !empty($built['data']), $target.' conversion failed');
    $conditional = build(
        "#!machine:".$target."\nLET A=6*7\nPRINT A\nSTOP\n#!end-machine:\n"
        ."#!machine:C64\nTHIS IS INACTIVE SOURCE\n#!end-machine:\n",
        $target, $format, ['labels' => true]
    );
    check(!empty($conditional['ok']) && !empty($conditional['data']),
        $target.' line-number-free source or machine conditionals failed');
}
check(normalizeMachineType('TK90X') === 'TK90', 'TK90X spelling did not normalize to the TK90 target');
foreach ([
    'tc2048' => 16384, 'ts1500' => 8192, 'tk85' => 10240, 'tk90' => 16384, 'tk95' => 16384,
] as $role => $bytes) {
    check(editorRomRoleInfo($role)['bytes'] === $bytes, $role.' firmware role has the wrong exact size');
}
$commodoreLoads = [
    'C64' => 0x0801, 'VIC20' => 0x1001, 'PET' => 0x0401, 'CBM' => 0x0401,
    'PLUS4' => 0x1001, 'C128' => 0x1C01,
];
$first = $catalog['machines'][0];
check(in_array('PRINT', $first['keywords'], true), 'Spectrum keywords must derive from the engine');
check(in_array('machine-not-sub-type', $first['directives'], true), 'Missing converter conditional');
check(!in_array('dos', $first['directives'], true), 'Unrelated switch cases leaked into directives');
$spectrum = array_values(array_filter($catalog['machines'], fn($machine) => $machine['id'] === 'SPECTRUM'))[0];
check($spectrum['runAdapters'] === [[
    'emulator' => 'jsspeccy3', 'format' => 'tap', 'model' => 48, 'requiresRom' => true,
]], 'Spectrum TAP must advertise its explicit JSSpeccy 48K adapter');
foreach ($catalog['machines'] as $machine) {
    check(in_array($machine['runCoverage']['status'], ['available', 'prepared', 'blocked'], true),
        'Missing accurate Run status for '.$machine['id']);
    check($machine['runCoverage']['reason'] !== '', 'Missing Run coverage explanation');
    if ($machine['id'] === 'C64') {
        check($machine['runAdapters'] === [[
            'emulator' => 'c64js', 'format' => 'prg', 'model' => 'c64', 'requiresRom' => true,
        ]], 'Only the explicit C64 PRG adapter may be advertised');
    }
    if ($machine['id'] === 'VIC20') {
        check($machine['runAdapters'] === [[
            'emulator' => 'zx84', 'format' => 'prg', 'model' => 'vic20', 'requiresRom' => true,
        ]], 'Only the exact unexpanded VIC-20 PRG adapter may be advertised');
        check($machine['runCoverage']['status'] === 'available',
            'Firmware-backed VIC-20 PRG coverage must be marked available');
    }
    if ($machine['id'] === 'PLUS4') {
        check($machine['runAdapters'] === [[
            'emulator' => 'zx84', 'format' => 'prg', 'model' => 'plus4', 'requiresRom' => true,
        ]], 'Only the exact Plus/4 BASIC 3.5 PRG adapter may be advertised');
        check($machine['runCoverage']['status'] === 'available',
            'Firmware-backed Plus/4 PRG coverage must be marked available');
    }
    if ($machine['id'] === 'PLUS3') {
        check($machine['runAdapters'] === [[
            'emulator' => 'zx84', 'format' => 'dos', 'model' => 'zx128kplus3', 'requiresRom' => true,
        ]], 'Only genuine +3 hardware with the DOS loader may be advertised');
    }
    if ($machine['id'] === 'ZX80') {
        check($machine['runAdapters'] === [[
            'emulator' => 'zx84', 'format' => 'o', 'model' => 'zx80', 'requiresRom' => true,
        ]], 'Only native ZX80 .o output may advertise the exact ZX80 adapter');
    }
    if ($machine['id'] === 'ZX81') {
        check($machine['runAdapters'] === [[
            'emulator' => 'zx84', 'format' => 'p', 'model' => 'zx81', 'requiresRom' => true,
        ]], 'Only native ZX81 .p output may advertise the exact ZX81 adapter');
    }
    if (in_array($machine['id'], ['CPC464', 'CPC664', 'CPC6128'], true)) {
        $expectedCpcAdapters = [[
            'emulator' => 'zx84', 'format' => 'cdt', 'model' => strtolower($machine['id']), 'requiresRom' => true,
        ]];
        if ($machine['id'] === 'CPC464' || in_array($machine['id'], ['CPC664', 'CPC6128'], true)) {
            $expectedCpcAdapters[] = [
                'emulator' => 'zx84', 'format' => 'dsk', 'model' => strtolower($machine['id']), 'requiresRom' => true,
            ];
        }
        check($machine['runAdapters'] === $expectedCpcAdapters,
            'Only exact CPC cassette models and built-in disk models may advertise their Run paths');
        check($machine['runCoverage']['status'] === 'available', 'Verified CPC Run must be available');
        check(array_column($machine['formats'], 'id') === ['bas', 'raw', 'dsk', 'cdt', 'wav'],
            'All CPC download formats must remain available');
    }
    if ($machine['id'] === 'BBCMICRO') {
        check($machine['runAdapters'] === [[
            'emulator' => 'jsbeeb', 'format' => 'bbc',
            'model' => 'bbc-model-b-os12-basic2', 'requiresRom' => true,
        ]], 'Only verified 32 KiB BBC Model B hardware may advertise native BASIC Run');
        check($machine['runCoverage']['status'] === 'available', 'Verified BBC Model B Run must be available');
    }
    if ($machine['id'] === 'BBCMASTER') {
        check($machine['runAdapters'] === [[
            'emulator' => 'jsbeeb', 'format' => 'bbc',
            'model' => 'bbc-master128-mos320-basic4', 'requiresRom' => true,
        ]], 'BBC Master must advertise only its separately tested Master adapter');
        check($machine['runCoverage']['status'] === 'available',
            'BBC Master becomes available only after its own real BASIC IV test');
        check(strpos($machine['runCoverage']['reason'], 'MOS 3.20') !== false
            && strpos($machine['runCoverage']['reason'], 'BASIC IV') !== false,
            'BBC Master coverage must name its Master-specific firmware');
    }
    if ($machine['id'] === 'ELECTRON') {
        check($machine['runAdapters'] === [[
            'emulator' => 'elkjs', 'format' => 'bbc',
            'model' => 'electron-os-basic2', 'requiresRom' => true,
        ]], 'Electron must advertise only its own verified hardware adapter');
        check($machine['runCoverage']['status'] === 'available', 'Verified Electron Run must be available');
    }
    if ($machine['id'] === 'LAMBDA1' || $machine['id'] === 'LAMBDA2') {
        $lambdaModel = $machine['id'] === 'LAMBDA2' ? 'lambda8300colour' : 'lambda8300';
        check($machine['runAdapters'] === [[
            'emulator' => 'zx84', 'format' => 'p',
            'model' => $lambdaModel, 'requiresRom' => true,
        ], [
            'emulator' => 'zx84', 'format' => 'wav',
            'model' => $lambdaModel, 'requiresRom' => true,
        ]], 'Lambda must advertise its distinct model for native .p and WAV');
    }
    if ($machine['id'] === 'TIMEX') {
        check($machine['runAdapters'] === [
            ['emulator' => 'zx84', 'format' => 'tap', 'model' => 'ts2068', 'requiresRom' => true],
            ['emulator' => 'zx84', 'format' => 'tzx', 'model' => 'ts2068', 'requiresRom' => true],
            ['emulator' => 'zx84', 'format' => 'wav', 'model' => 'ts2068', 'requiresRom' => true],
            ['emulator' => 'zx84', 'format' => 'raw', 'model' => 'ts2068', 'requiresRom' => true],
        ], 'Timex must advertise the tested cassette and raw Run formats');
        check($machine['runCoverage']['status'] === 'available', 'Verified Timex Run must be available');
    }
    if (!in_array($machine['id'], ['SPECTRUM', 'TIMEX', 'TC2048', 'TS1500', 'C64', 'VIC20', 'PLUS4', 'PLUS3', 'ZX80', 'ZX81', 'LAMBDA1', 'LAMBDA2', 'CPC464', 'CPC664', 'CPC6128', 'BBCMICRO', 'BBCMASTER', 'ELECTRON'], true)) {
        check($machine['runAdapters'] === [], 'Run adapter leaked to unsupported machine '.$machine['id']);
    }
}
$petTargets = [
    'PET' => ['Commodore PET', 'Commodore BASIC 2.0'],
    'CBM' => ['Commodore PET/CBM', 'Commodore BASIC 4.0'],
];
foreach ($petTargets as $target => [$name, $basic]) {
    $machine = array_values(array_filter($catalog['machines'], fn($item) => $item['id'] === $target))[0];
    check($machine['name'] === $name && strpos($machine['description'], $basic) !== false,
        $target.' must remain a distinct, accurately labelled PET target');
    check($machine['runAdapters'] === [], $target.' must not advertise an unverified Run adapter');
    check($machine['runCoverage']['status'] === 'blocked',
        $target.' must remain blocked until licensing and exact firmware-backed tests are established');
    check(strpos($machine['runCoverage']['reason'], 'redistribution terms') !== false,
        $target.' coverage must explain the current offline redistribution blocker');
}

foreach ($catalog['machines'] as $machine) {
    foreach ($machine['formats'] as $format) {
        $result = build($machine['sample'], $machine['id'], $format['id']);
        check($result['ok'] && $result['bytes'] > 0, 'No output for '.$machine['id'].'/'.$format['id']);
        $binary = base64_decode($result['data'], true);
        check(strlen($binary) === $result['bytes'], 'Incorrect byte count');
        check(substr($result['filename'], -strlen($format['extension'])) === $format['extension'], 'Wrong extension');
        if ($format['id'] === 'tap' && in_array($machine['id'], ['SPECTRUM', 'TIMEX'], true)) {
            check(count(tapBlocks($binary)) === 2, 'Expected two TAP blocks');
        }
        if ($format['id'] === 'wav') {
            check(substr($binary, 0, 4) === 'RIFF' && substr($binary, 8, 4) === 'WAVE', 'Invalid WAV signature');
            check(unpack('V', substr($binary, 4, 4))[1] + 8 === strlen($binary), 'Wrong WAV RIFF length');
        }
        if ($format['id'] === 'tzx') {
            check(substr($binary, 0, 8) === "ZXTape!\x1a", 'Invalid TZX signature');
        }
        if ($format['id'] === 'dos') {
            check(substr($binary, 0, 8) === 'PLUS3DOS', 'Missing DOS header');
            $sum = array_sum(unpack('C*', substr($binary, 0, 127))) & 255;
            check($sum === ord($binary[127]), 'DOS checksum mismatch');
        }
        if ($format['id'] === 'prg') {
            $loadAddress = $commodoreLoads[$machine['id']] ?? null;
            check($loadAddress !== null, 'Unexpected PRG target '.$machine['id']);
            check(littleWord($binary, 0) === $loadAddress, 'Wrong '.$machine['id'].' load address');
            $position = 2;
            while (($next = littleWord($binary, $position)) !== 0) {
                $position = $next - $loadAddress + 2;
                check($position > 2 && $position + 2 <= strlen($binary), 'Broken C64 line chain');
            }
            check($position + 2 === strlen($binary), 'C64 line chain does not end at EOF');
            $raw = build($machine['sample'], $machine['id'], 'raw');
            check(base64_decode($raw['data']) === substr($binary, 2),
                $machine['id'].' raw output must omit the PRG load address');
        }
        if ($format['id'] === 'd64') {
            check(strlen($binary) === 174848, 'Wrong D64 image size');
            $directory = d64Offset(18, 1);
            check(ord($binary[$directory + 2]) === 0x82, 'Missing closed PRG directory entry');
            $track = ord($binary[$directory + 3]);
            $sector = ord($binary[$directory + 4]);
            $recovered = '';
            $visited = [];
            while ($track !== 0) {
                $key = "$track/$sector";
                check(!isset($visited[$key]), 'D64 cyclic file chain');
                $visited[$key] = true;
                $offset = d64Offset($track, $sector);
                $track = ord($binary[$offset]);
                $sector = ord($binary[$offset + 1]);
                $recovered .= substr($binary, $offset + 2, $track === 0 ? $sector - 1 : 254);
            }
            $prg = build($machine['sample'], 'C64', 'prg');
            check($recovered === base64_decode($prg['data']), 'D64 file contents differ from PRG');
        }
    }
}

$result = build("10 PRINT \"HELLO\"\n", 'SPECTRUM', 'tap', ['tapeName' => 'ABCDEFGHIJ']);
check(substr(base64_decode($result['data']), 4, 10) === 'ABCDEFGHIJ', 'Ten-character TAP name was truncated');
$plain = build("10 PRINT \"HELLO\"\n", 'SPECTRUM', 'raw');
check(build("\xEF\xBB\xBF10 PRINT \"HELLO\"\r\n", 'SPECTRUM', 'raw')['data'] === $plain['data'], 'BOM/CRLF changed output');
check(build("10 PRINT \"HELLO\"\r", 'SPECTRUM', 'raw')['data'] === $plain['data'], 'Mac line endings changed output');
$warnings = build("#!warning:PLEASE CHECK\n10 PRINT \"HELLO\"\n");
check(count(array_filter($warnings['diagnostics'], function ($d) {
    return strpos($d['message'], 'PLEASE CHECK') !== false;
})) === 1, 'Converter warning was lost');
$labeled = build("@START:\nPRINT \"@START\"\nGOTO @START\n", 'SPECTRUM', 'raw', ['labels' => true]);
check(strpos(base64_decode($labeled['data']), '"@START"') !== false, 'Label replacement changed a quoted literal');
$conditional = build("#!machine:ZX81, SPECTRUM\n10 PRINT \"HELLO\"\n#!end-machine:\n", 'SPECTRUM', 'raw');
check($conditional['data'] === $plain['data'], 'Spaced machine list incorrectly excluded source');
$syntaxOnly = editorConvert([
    'source' => "#!machine:SPECTRUM\n10 PRINT \"CHECK\"\n#!end-machine:\n"
        ."#!machine:C64\nNOT A NUMBERED LINE\n#!end-machine:\n",
    'machine' => 'SPECTRUM', 'format' => 'tap', 'filename' => 'check.bas',
], true);
check($syntaxOnly['ok'] === true && !array_key_exists('data', $syntaxOnly),
    'Syntax-only conversion returned a download instead of diagnostics');
fails(fn() => editorConvert([
    'source' => "10 PRINT \"CHECK\"\n10 PRINT \"DUPLICATE\"\n",
    'machine' => 'SPECTRUM', 'format' => 'tap', 'filename' => 'check.bas',
], true), 'Syntax-only conversion did not report an active-machine line error');
$joined = build("10 PRINT \\\n\"HELLO\"\n", 'SPECTRUM', 'raw');
check($joined['data'] === $plain['data'], 'Line continuation changed generated bytes');
$vars = build("#!basic-vars:A=23\n10 PRINT A\n", 'SPECTRUM', 'tap');
check(strlen(base64_decode($vars['data'])) > 20, 'Variables conversion failed');
$newDialectSamples = [
    ['CBM', "10 DLOAD \"FILE\"\n", "\xD6\x20\x22FILE\x22", 'CBM BASIC 4.0 DLOAD token'],
    ['PLUS4', "10 GRAPHIC 1\n", "\xDE\x20\x31", 'Plus/4 BASIC 3.5 GRAPHIC token'],
    ['C128', "10 BANK 0,1:GRAPHIC 2\n20 PRINT POT(1)\n",
        "\xFE\x02\x20\x30\x2C\x31", 'C128 BASIC 7.0 BANK extended token'],
];
foreach ($newDialectSamples as [$target, $program, $token, $description]) {
    $result = build($program, $target, 'prg');
    check(strpos(base64_decode($result['data']), $token) !== false, $description);
}
$c128Bytes = base64_decode(build("10 BANK 0,1:GRAPHIC 2\n20 PRINT POT(1)\n", 'C128', 'prg')['data']);
check(strpos($c128Bytes, "\xDE\x20\x32") !== false, 'C128 BASIC 7.0 GRAPHIC token');
check(strpos($c128Bytes, "\xCE\x02\x28\x31\x29") !== false, 'C128 BASIC 7.0 POT extended token');
foreach ($commodoreLoads as $target => $loadAddress) {
    $binary = base64_decode(build("10 PRINT \"COMMON TOKEN\"\n", $target, 'prg')['data']);
    check(strpos($binary, "\x99\x20\x22COMMON TOKEN\x22") !== false,
        $target.' did not tokenize the common Commodore PRINT statement');
}
$lowercaseCommodore = build("10 print \"hello world\"\n", 'VIC20', 'prg',
    ['commodoreSwapCase' => true]);
check(strpos(base64_decode($lowercaseCommodore['data']), "\x99\x20\x22HELLO WORLD\x22") !== false,
    'Commodore lowercase mode did not map lowercase text to the unshifted character set');
$namedD64 = build("10 PRINT \"DISK TEST\"\n", 'C64', 'd64', [
    'tapeName' => 'RETRO-TEST-12345', 'diskName' => 'WORK DISK',
]);
$namedD64Bytes = base64_decode($namedD64['data']);
$directoryOffset = d64Offset(18, 1);
$bamOffset = d64Offset(18, 0);
check(substr($namedD64Bytes, $directoryOffset + 5, 16) === str_pad('RETRO-TEST-12345', 16, "\xA0"),
    'D64 program name was not stored in the directory');
check(substr($namedD64Bytes, $bamOffset + 144, 16) === str_pad('WORK DISK', 16, "\xA0"),
    'D64 disk name was not stored in the BAM');
check(normalizeMachineType('VIC-20') === 'VIC20', 'VIC-20 machine alias was not normalized');
check(normalizeMachineType('PLUS/4') === 'PLUS4', 'Plus/4 machine alias was not normalized');
foreach ([
    ['source' => 'PRINT "MISSING NUMBER"'], ['source' => "20 PRINT 1\n10 PRINT 2\n"],
    ['source' => '10 PRINT "UNCLOSED'], ['source' => "10 PRINT \\"],
    ['source' => "10 LET A=1e999\n"],
    ['source' => '#!unknown:value'], ['source' => '#!machine'],
    ['source' => "10 PRINT \"\0\""], ['source' => str_repeat('x', 65537)],
    ['source' => "10 PRINT 1\n", 'machine' => 'BBC'],
    ['source' => "10 PRINT 1\n", 'machine' => 'C64', 'format' => 'wav'],
    ['source' => "10 PRINT 1\n", 'machine' => 'VIC20', 'format' => 'd64'],
    ['source' => "10 PRINT 1\n", 'machine' => 'SPECTRUM', 'commodoreSwapCase' => true],
    ['source' => "10 PRINT 1\n", 'machine' => 'C64', 'format' => 'prg', 'diskName' => 'MY DISK'],
    ['source' => "10 PRINT 1\n", 'machine' => 'C64', 'format' => 'd64', 'tapeName' => 'TOO-LONG-PROGRAM-NAME'],
    ['source' => "10 PRINT 1\n", 'machine' => 'C64', 'format' => 'd64', 'diskName' => 'BAD:NAME'],
    ['source' => "10 PRINT 1\n", 'machine' => 'VIC20', 'commodoreSwapCase' => 'true'],
    ['source' => "10 PRINT 1\n", 'filename' => '../file.php'],
    ['source' => "10 PRINT 1\n", 'tapeName' => '<script>'],
    ['source' => "10 PRINT 1\n", 'labels' => 'false'],
    ['source' => "#!error:STOP REQUEST\n10 PRINT 1\n"],
] as $invalid) {
    fails(function () use ($invalid) {
        editorConvert(array_merge(['source' => '', 'machine' => 'SPECTRUM',
            'format' => 'tap', 'filename' => 'test.bas'], $invalid));
    }, 'Invalid input produced success: '.json_encode($invalid));
}
check(build("10 PRINT \"RECOVERED\"\n")['ok'], 'Failure corrupted subsequent conversion state');
$after = glob(sys_get_temp_dir().'/batoco-editor-*') ?: [];
check(array_diff($after, $before) === [], 'Temporary conversion files were left behind');
echo "Passed $checks checks across every advertised machine/container and failure cleanup.\n";
