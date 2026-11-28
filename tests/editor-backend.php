<?php
declare(strict_types=1);

ob_start();
require_once dirname(__DIR__).'/batoco-editor/server/conversion.php';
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

$before = glob(sys_get_temp_dir().'/batoco-editor-*') ?: [];
check($bootstrapOutput === '', 'Loading the library executed conversion or emitted output');
$catalog = editorCatalog();
check(count($catalog['machines']) === 10, 'Expected the ten machines currently in the converter');
$first = $catalog['machines'][0];
check(in_array('PRINT', $first['keywords'], true), 'Spectrum keywords must derive from the engine');
check(in_array('machine-not-sub-type', $first['directives'], true), 'Missing converter conditional');
check(!in_array('dos', $first['directives'], true), 'Unrelated switch cases leaked into directives');

foreach ($catalog['machines'] as $machine) {
    foreach ($machine['formats'] as $format) {
        $result = build($machine['sample'], $machine['id'], $format['id']);
        check($result['ok'] && $result['bytes'] > 0, 'No output for '.$machine['id'].'/'.$format['id']);
        $binary = base64_decode($result['data'], true);
        check(strlen($binary) === $result['bytes'], 'Incorrect byte count');
        check(substr($result['filename'], -strlen($format['extension'])) === $format['extension'], 'Wrong extension');
        if ($format['id'] === 'tap') {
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
            check(littleWord($binary, 0) === 0x0801, 'Wrong C64 load address');
            $position = 2;
            while (($next = littleWord($binary, $position)) !== 0) {
                $position = $next - 0x0801 + 2;
                check($position > 2 && $position + 2 <= strlen($binary), 'Broken C64 line chain');
            }
            check($position + 2 === strlen($binary), 'C64 line chain does not end at EOF');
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
$joined = build("10 PRINT \\\n\"HELLO\"\n", 'SPECTRUM', 'raw');
check($joined['data'] === $plain['data'], 'Line continuation changed generated bytes');
$vars = build("#!basic-vars:A=23\n10 PRINT A\n", 'SPECTRUM', 'tap');
check(strlen(base64_decode($vars['data'])) > 20, 'Variables conversion failed');
foreach ([
    ['source' => 'PRINT "MISSING NUMBER"'], ['source' => "20 PRINT 1\n10 PRINT 2\n"],
    ['source' => '10 PRINT "UNCLOSED'], ['source' => "10 PRINT \\"],
    ['source' => "10 LET A=1e999\n"],
    ['source' => '#!unknown:value'], ['source' => '#!machine'],
    ['source' => "10 PRINT \"\0\""], ['source' => str_repeat('x', 65537)],
    ['source' => "10 PRINT 1\n", 'machine' => 'BBC'],
    ['source' => "10 PRINT 1\n", 'machine' => 'C64', 'format' => 'wav'],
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
