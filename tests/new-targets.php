<?php
declare(strict_types=1);
require_once __DIR__.'/../batoco-editor/server/conversion.php';

$checks = 0;
function verifyNew(bool $ok, string $message): void {
    global $checks;
    if (!$ok) throw new RuntimeException($message);
    $checks++;
}
function convertNew(string $id, string $format, string $source, array $options = []): array {
    return editorConvert($options + [
        'machine' => $id, 'format' => $format, 'source' => $source, 'filename' => 'example.bas',
    ]);
}
function unzipStored(string $zip): array {
    $files = [];
    $offset = 0;
    while (substr($zip, $offset, 4) === "PK\x03\x04") {
        $header = unpack('Vsignature/vversion/vflags/vmethod/vtime/vdate/Vcrc/Vsize/Voriginal/vname/vextra',
            substr($zip, $offset, 30));
        verifyNew($header['method'] === 0 && $header['flags'] === 0, 'Unexpected ZIP method');
        $name = substr($zip, $offset + 30, $header['name']);
        $start = $offset + 30 + $header['name'] + $header['extra'];
        $bytes = substr($zip, $start, $header['size']);
        verifyNew(strlen($bytes) === $header['original'], 'ZIP length mismatch');
        verifyNew(sprintf('%u', crc32($bytes)) === sprintf('%u', $header['crc']), 'ZIP CRC mismatch');
        $files[$name] = $bytes;
        $offset = $start + $header['size'];
    }
    verifyNew(substr($zip, $offset, 4) === "PK\x01\x02", 'ZIP central directory missing');
    verifyNew(substr($zip, -22, 4) === "PK\x05\x06", 'ZIP end record missing');
    return $files;
}

$catalog = editorCatalog();
$machines = array_column($catalog['machines'], null, 'id');
$newIds = ['BBCMODELA','BBCMICRO','BBCMASTER','ELECTRON','ACORNATOM','MSX1','MSX2',
    'ORIC1','ATMOS','ATARIBASICA','ATARIBASICB','ATARIBASICC','ATARI400','ATARI800',
    'ATARI600XL','ATARI800XL','ATARI800XLB','ATARI800XLC','ATARI65XE','ATARI130XE',
    'ATARI800XE','ATARIXEGS','CPC464','CPC664','CPC6128'];
foreach ($newIds as $id) {
    $machine = $machines[$id];
    verifyNew(in_array('PRINT', $machine['keywords'], true), "$id missing PRINT vocabulary");
    if (in_array($id, ['CPC464', 'CPC664', 'CPC6128'], true)) {
        $formats = ['cdt', 'dsk'];
        verifyNew(array_column($machine['runAdapters'], 'format') === $formats
            && $machine['runAdapters'][0]['model'] === strtolower($id)
            && $machine['runCoverage']['status'] === 'available',
            "$id must expose only its exact verified cassette/disk Run paths");
    } elseif ($id === 'BBCMICRO') {
        verifyNew(array_column($machine['runAdapters'], 'format') === ['bbc']
            && $machine['runAdapters'][0]['model'] === 'bbc-model-b-os12-basic2'
            && $machine['runCoverage']['status'] === 'available',
            'BBC Model B must expose only its verified native BASIC Run');
    } elseif ($id === 'BBCMASTER') {
        verifyNew(array_column($machine['runAdapters'], 'format') === ['bbc']
            && $machine['runAdapters'][0]['model'] === 'bbc-master128-mos320-basic4'
            && $machine['runCoverage']['status'] === 'available',
            'BBC Master must expose only its separately verified BASIC IV Run');
    } elseif ($id === 'ELECTRON') {
        verifyNew(array_column($machine['runAdapters'], 'format') === ['bbc']
            && $machine['runAdapters'][0]['model'] === 'electron-os-basic2'
            && $machine['runCoverage']['status'] === 'available',
            'Electron must expose only its separately verified native BASIC Run');
    } else {
        verifyNew($machine['runAdapters'] === [] && $machine['runCoverage']['status'] === 'blocked',
            "$id incorrectly enabled Run");
    }
    foreach ($machine['formats'] as $format) {
        $program = "10 PRINT \"HELLO\"\n20 GOTO 10\n";
        $built = convertNew($id, $format['id'], $program);
        verifyNew($built['filename'] === 'example.'.$format['extension'], "$id wrong download name");
        $wrapped = convertNew($id, $format['id'],
            "#!machine:SPECTRUM, $id\n".$program."#!end-machine:\n");
        verifyNew($wrapped['data'] === $built['data'], "$id machine include block changed output");
        $bytes = base64_decode($built['data'], true);
        if (in_array($format['id'], ['bbc','atom','msx','atari'], true)) {
            verifyNew($built['mime'] === 'application/zip', "$id bundle MIME mismatch");
            $files = unzipStored($bytes);
            verifyNew(array_keys($files) === $built['artifacts'], "$id artifact list mismatch");
            verifyNew(count($files) === 2, "$id paired output was lost");
            if ($format['id'] === 'bbc') {
                verifyNew(substr($files['example.uef'], 0, 10) === "UEF File!\0", "$id UEF signature");
                verifyNew(substr($files['example.bbc'], 0, 3) === "\x0d\x00\x0a", "$id BBC line header");
                verifyNew(strpos($files['example.bbc'], "\xf1") !== false, "$id BBC PRINT token");
                verifyNew(substr($files['example.bbc'], -2) === "\x0d\xff", "$id BBC terminator");
                if (in_array($id, ['BBCMASTER', 'ELECTRON'], true)) {
                    verifyNew(base64_decode($built['runTape']['data'], true) === $files['example.uef'],
                        "$id Run payload must match the paired UEF cassette");
                } elseif ($id === 'BBCMICRO') {
                    verifyNew(base64_decode($built['runProgram']['data'], true) === $files['example.bbc'],
                        "$id Run payload must match the native .bbc member, not the paired ZIP");
                }
            } elseif ($format['id'] === 'atom') {
                verifyNew($files['example.bin'] === "\r\x00\x0aPRINT \"HELLO\"\r\x00\x14GOTO 10\r\xff",
                    'Atom must preserve its ASCII keywords, not BBC token bytes');
                verifyNew(substr($files['example.uef'], 0, 10) === "UEF File!\0", 'Atom UEF signature');
            } elseif ($format['id'] === 'msx') {
                verifyNew($files['example.bas'][0] === "\xff", "$id MSX BAS signature");
                verifyNew(strpos($files['example.bas'], "\x91 \"HELLO\"") !== false, "$id MSX PRINT token");
                verifyNew(substr($files['example.cas'], 0, 8) === "\x1f\xa6\xde\xba\xcc\x13\x7d\x74",
                    "$id MSX CAS signature");
            } else {
                verifyNew(substr($files['example.bas'], 0, 4) === "\0\0\0\x01", "$id Atari BAS header");
                verifyNew(substr($files['example.cas'], 0, 4) === 'FUJI', "$id Atari CAS signature");
            }
        } elseif ($format['id'] === 'tap') {
            verifyNew(substr($bytes, 0, 4) === "\x16\x16\x16\x24", "$id Oric TAP signature");
            verifyNew(strpos($bytes, "\xba") !== false, "$id Oric PRINT token");
            $raw = base64_decode(convertNew($id, 'raw', $program)['data']);
            $nameEnd = strpos($bytes, "\0", 13);
            verifyNew(substr($bytes, $nameEnd + 1) === $raw, "$id Oric TAP payload differs from raw");
        } elseif ($format['id'] === 'bas') {
            verifyNew(substr($bytes, 9, 3) === 'BAS', "$id AMSDOS filename extension");
            verifyNew(ord($bytes[18]) === 0, "$id AMSDOS BASIC file type");
            verifyNew((array_sum(unpack('C*', substr($bytes, 0, 67))) & 65535)
                === unpack('v', substr($bytes, 67, 2))[1], "$id AMSDOS checksum");
            $raw = base64_decode(convertNew($id, 'raw', $program)['data']);
            verifyNew(substr($bytes, 128) === $raw, "$id AMSDOS payload differs from raw");
        } elseif ($format['id'] === 'dsk') {
            verifyNew(strpos($bytes, 'MV - CPCEMU Disk-File') === 0 && strlen($bytes) === 194816,
                "$id DSK signature or size");
        } elseif ($format['id'] === 'cdt') {
            verifyNew(substr($bytes, 0, 8) === "ZXTape!\x1a", "$id CDT signature");
        } elseif ($format['id'] === 'wav') {
            verifyNew(substr($bytes, 0, 4) === 'RIFF' && substr($bytes, 8, 4) === 'WAVE', "$id WAV signature");
            verifyNew(unpack('V', substr($bytes, 4, 4))[1] + 8 === strlen($bytes), "$id WAV RIFF size");
        }
    }
}
verifyNew($machines['ATARI800XL']['formats'] === [] && $machines['ATARI800XL']['warning'] !== null,
    'Ambiguous Atari 800XL must direct users to a specific revision');
verifyNew(!in_array('EDIT', $machines['BBCMODELA']['keywords'], true)
    && in_array('EDIT', $machines['BBCMASTER']['keywords'], true), 'BBC BASIC version vocabulary leaked');
verifyNew(!in_array('FILL', $machines['CPC464']['keywords'], true)
    && in_array('FILL', $machines['CPC6128']['keywords'], true), 'CPC BASIC version vocabulary leaked');
verifyNew(!in_array('STORE', $machines['ORIC1']['keywords'], true)
    && in_array('STORE', $machines['ATMOS']['keywords'], true), 'Oric BASIC version vocabulary leaked');
foreach ([
    ['ATARI800XL','atari',"10 PRINT 1\n"],
    ['BBCMICRO','wav',"10 PRINT 1\n"],
    ['CPC464','bas',"20 PRINT 1\n10 PRINT 2\n"],
    ['MSX1','msx',"PRINT 1\n"],
    ['ORIC1','tap',"10 STORE A\n"],
] as [$id, $format, $source]) {
    $failed = false;
    try { convertNew($id, $format, $source); } catch (Throwable $error) { $failed = true; }
    verifyNew($failed, "$id failed to reject invalid input/format");
}
echo "Passed $checks new-target checks.\n";
