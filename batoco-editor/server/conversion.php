<?php
declare(strict_types=1);

require_once __DIR__.'/catalog.php';

function editorRemoveDirectory(string $directory): void
{
    if (!is_dir($directory)) {
        return;
    }
    foreach (scandir($directory) ?: [] as $name) {
        if ($name !== '.' && $name !== '..') {
            $path = $directory.DIRECTORY_SEPARATOR.$name;
            if (is_file($path)) {
                @unlink($path);
            }
        }
    }
    @rmdir($directory);
}

/** Build an uncompressed ZIP with only PHP's core string/CRC functions. */
function editorBuildZip(array $files): string
{
    $body = '';
    $directory = '';
    $count = 0;
    foreach ($files as $name => $data) {
        if (!is_string($name) || !preg_match('/^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/D', $name)
            || !is_string($data)) {
            throw new RuntimeException('The converter returned an invalid bundled output file.');
        }
        $nameBytes = $name;
        $size = strlen($data);
        $crc = (int) sprintf('%u', crc32($data));
        $offset = strlen($body);
        $body .= pack('VvvvvvVVVvv', 0x04034b50, 20, 0, 0, 0, 0, $crc,
            $size, $size, strlen($nameBytes), 0).$nameBytes.$data;
        $directory .= pack('VvvvvvvVVVvvvvvVV', 0x02014b50, 20, 20, 0, 0, 0, 0,
            $crc, $size, $size, strlen($nameBytes), 0, 0, 0, 0, 0, $offset).$nameBytes;
        $count++;
    }
    $directoryOffset = strlen($body);
    $body .= $directory;
    $body .= pack('VvvvvVVv', 0x06054b50, 0, 0, $count, $count,
        strlen($directory), $directoryOffset, 0);
    return $body;
}

/** No user-supplied path, PHP code or command is evaluated or executed. */
function editorConvert(array $request, bool $diagnosticsOnly = false): array
{
    foreach (['source', 'machine', 'format', 'filename'] as $field) {
        if (!isset($request[$field]) || !is_string($request[$field])) {
            throw new InvalidArgumentException('Please provide a text '.$field.'.');
        }
    }
    $source = $request['source'];
    if (strlen($source) > 65536) {
        throw new LengthException('Source is too large. The editor accepts up to 64 KiB.');
    }
    if (trim($source) === '') {
        throw new InvalidArgumentException('Write or open a BASIC program before converting.');
    }
    if (strpos($source, "\0") !== false) {
        throw new InvalidArgumentException('Source contains a null byte. Open a BASIC text file, not a binary.');
    }
    $catalog = editorCatalog();
    $machine = null;
    foreach ($catalog['machines'] as $entry) {
        if ($entry['id'] === $request['machine']) {
            $machine = $entry;
            break;
        }
    }
    if ($machine === null) {
        throw new InvalidArgumentException('Select a supported target machine.');
    }
    $format = null;
    foreach ($machine['formats'] as $entry) {
        if ($entry['id'] === $request['format']) {
            $format = $entry;
            break;
        }
    }
    if ($format === null) {
        throw new InvalidArgumentException('This output format is not available for the selected machine.');
    }
    if ($format['id'] === 'wav' && strlen($source) > 8192) {
        throw new LengthException('WAV conversion is limited to 8 KiB of source to bound audio generation. Choose a tape image for larger programs.');
    }
    $filename = $request['filename'];
    if (!preg_match('/^[A-Za-z0-9][A-Za-z0-9 _.-]{0,79}$/D', $filename)) {
        throw new InvalidArgumentException('Use a filename of up to 80 letters, digits, spaces, dots, underscores or hyphens, without a path.');
    }
    $stem = pathinfo($filename, PATHINFO_FILENAME);
    if ($stem === '') {
        $stem = 'program';
    }
    if (isset($request['labels']) && !is_bool($request['labels'])) {
        throw new InvalidArgumentException('Label mode must be true or false.');
    }
    if (isset($request['commodoreSwapCase']) && !is_bool($request['commodoreSwapCase'])) {
        throw new InvalidArgumentException('Commodore lowercase mode must be true or false.');
    }
    $isCommodore = $machine['family'] === 'Commodore';
    if (($request['commodoreSwapCase'] ?? false) && !$isCommodore) {
        throw new InvalidArgumentException('Commodore lowercase mode is only available for Commodore machines.');
    }
    $tapeName = $request['tapeName'] ?? '';
    $isD64 = $machine['id'] === 'C64' && $format['id'] === 'd64';
    $nameLimit = $isD64 ? 16 : ([
        'ACORNATOM' => 13,
        'ORIC1' => 17, 'ATMOS' => 17,
    ][$machine['id']] ?? 10);
    if (in_array($machine['id'], ['ATARIBASICA', 'ATARIBASICB', 'ATARIBASICC', 'ATARI400',
        'ATARI800', 'ATARI600XL', 'ATARI800XLB', 'ATARI800XLC', 'ATARI65XE', 'ATARI130XE',
        'ATARI800XE', 'ATARIXEGS'], true)) {
        $nameLimit = 255;
    }
    if (!is_string($tapeName) || !preg_match('/^[A-Za-z0-9 _.-]{0,'.$nameLimit.'}$/D', $tapeName)) {
        throw new InvalidArgumentException(($isD64 ? 'D64 program name' : 'Tape name')
            .' must be up to '.$nameLimit.' simple letters, digits, spaces, dots, underscores or hyphens.');
    }
    $diskName = $request['diskName'] ?? '';
    if (!is_string($diskName) || !preg_match('/^[A-Za-z0-9 _.-]{0,16}$/D', $diskName)) {
        throw new InvalidArgumentException('Disk name must be up to 16 simple letters, digits, spaces, dots, underscores or hyphens.');
    }
    if ($diskName !== '' && !$isD64) {
        throw new InvalidArgumentException('A disk name is only used for C64 D64 output.');
    }
    // Catch missing directive colons and unknown commands rather than silently dropping them.
    foreach (preg_split('/\r\n|\r|\n/', $source) as $i => $line) {
        if (strlen($line) > 4096) {
            throw new LengthException('Line '.($i + 1).' exceeds the 4096-byte line limit.');
        }
        if (substr(ltrim($line), 0, 2) === '#!') {
            if (!preg_match('/^\s*#!([a-z-]+):(.*)$/iD', $line, $m)
                || !in_array(strtolower($m[1]), $machine['directives'], true)) {
                throw new InvalidArgumentException('Unknown or malformed directive at source line '.($i + 1).'. Use #!directive:value.');
            }
        }
    }
    $directory = sys_get_temp_dir().DIRECTORY_SEPARATOR.'batoco-editor-'.bin2hex(random_bytes(16));
    if (!mkdir($directory, 0700)) {
        throw new RuntimeException('The PHP temporary directory is not writable.');
    }
    // Also clean up if PHP terminates the request because of time/memory limits.
    register_shutdown_function('editorRemoveDirectory', $directory);
    $baseLevel = ob_get_level();
    $previousDirectory = getcwd();
    $GLOBALS['parseOptions'] = null;
    $GLOBALS['basicLines'] = [];
    try {
        $input = $directory.DIRECTORY_SEPARATOR.'source.bas';
        if (file_put_contents($input, $source) !== strlen($source)) {
            throw new RuntimeException('Unable to write temporary source.');
        }
        $defaultExtension = [
            'bbc' => 'bbc', 'atom' => 'bin', 'msx' => 'bas', 'atari' => 'bas',
            'bas' => 'bas', 'dsk' => 'dsk', 'cdt' => 'cdt',
            'tap' => 'tap', 'raw' => 'bin',
        ][$format['id']] ?? (['SPECTRUM' => 'tap', 'TIMEX' => 'tap', 'C64' => 'prg',
            'VIC20' => 'prg', 'PET' => 'prg', 'CBM' => 'prg', 'PLUS4' => 'prg', 'C128' => 'prg',
            'PLUS3' => 'bas', 'NEXT' => 'bas', 'ZX80' => 'o'][$machine['id']] ?? 'p');
        if ($isD64) {
            $defaultExtension = 'd64';
        }
        // Keep native cassette/disk names related to the user's source filename,
        // while using a simple basename safe for every bundled serializer and ZIP.
        $outputStem = preg_replace('/[^A-Za-z0-9._-]/', '_', $stem);
        $output = $directory.DIRECTORY_SEPARATOR.$outputStem.'.'.$defaultExtension;
        $args = ['batoco.php', $input, '-m', $machine['id'], '-o', $output];
        if ($tapeName !== '' && (!$isCommodore || $isD64)) {
            array_push($args, '-n', $tapeName);
        }
        $flags = ['tzx' => '-z', 'wav' => '-w', 'd64' => '-d', 'raw' => '-r',
            'dsk' => '-dsk', 'cdt' => '-cdt'];
        if (isset($flags[$format['id']])) {
            $args[] = $flags[$format['id']];
        }
        if (($request['commodoreSwapCase'] ?? false) && $isCommodore) {
            $args[] = '-cs';
        }
        if ($diskName !== '' && $isD64) {
            array_push($args, '-dn', $diskName);
        }
        if ($request['labels'] ?? false) {
            $args[] = '-l';
        }
        $diagnostics = [];
        if ($machine['warning']) {
            $diagnostics[] = ['level' => 'warning', 'message' => $machine['warning']];
        }
        set_error_handler(function ($severity, $message) {
            if (strpos($message, 'Uninitialized string offset') !== false) {
                return true; // Legacy tokenizer's documented look-ahead convention.
            }
            if (!(error_reporting() & $severity)) {
                return false;
            }
            throw new RuntimeException('Converter encountered an invalid input or filesystem operation: '.$message);
        });
        ob_start();
        try {
            // In-process PHP call: works on XAMPP even when shell execution is disabled.
            batocoMain($args);
            $log = ob_get_contents();
        } finally {
            while (ob_get_level() > $baseLevel) {
                ob_end_clean();
            }
            restore_error_handler();
        }
        foreach (preg_split('/\r\n|\r|\n/', $log ?: '') as $line) {
            if (preg_match('/Warning:\s*(.*)/', $line, $match)) {
                $diagnostics[] = ['level' => 'warning', 'message' => $match[1]];
            }
        }
        if ($diagnosticsOnly) {
            return ['ok' => true, 'diagnostics' => $diagnostics];
        }
        $outputFiles = $GLOBALS['parseOptions']->outputFiles ?? [$GLOBALS['parseOptions']->outputFilename];
        if (!is_array($outputFiles) || !$outputFiles) {
            throw new RuntimeException('The converter did not report its output files.');
        }
        $artifacts = [];
        $totalBytes = 0;
        foreach ($outputFiles as $path) {
            if (!is_string($path) || dirname($path) !== $directory || !is_file($path)) {
                throw new RuntimeException('The converter did not produce an output file.');
            }
            clearstatcache(true, $path);
            $size = filesize($path);
            $totalBytes += $size;
            if ($totalBytes > 64 * 1024 * 1024) {
                throw new LengthException('Generated output exceeds the 64 MiB download limit.');
            }
            $contents = file_get_contents($path);
            if ($contents === false || $contents === '') {
                throw new RuntimeException('The converter returned an empty output file.');
            }
            $artifacts[basename($path)] = $contents;
        }
        $multiple = count($artifacts) > 1;
        $binary = $multiple ? editorBuildZip($artifacts) : reset($artifacts);
        if (strlen($binary) > 64 * 1024 * 1024) {
            throw new LengthException('Generated download exceeds the 64 MiB limit.');
        }
        $extension = $multiple ? 'zip' : $format['extension'];
        $runProgram = [];
        // Acorn cassette runners receive their native tape image without changing
        // the paired program/tape download ZIP. Model B still loads native .bbc.
        if (in_array($machine['id'], ['BBCMICRO', 'BBCMASTER', 'ELECTRON'], true) && $format['id'] === 'bbc') {
            foreach ($artifacts as $name => $contents) {
                $artifactExtension = strtolower(pathinfo($name, PATHINFO_EXTENSION));
                if (in_array($machine['id'], ['BBCMASTER', 'ELECTRON'], true) && $artifactExtension === 'uef') {
                    $runProgram = ['runTape' => ['data' => base64_encode($contents)]];
                } elseif ($machine['id'] !== 'ELECTRON' && $artifactExtension === 'bbc') {
                    $runProgram = ['runProgram' => ['data' => base64_encode($contents)]];
                }
            }
        }
        return array_merge(['ok' => true, 'filename' => $stem.'.'.$extension,
            'mime' => $multiple ? 'application/zip' : ($format['id'] === 'wav' ? 'audio/wav' : 'application/octet-stream'),
            'bytes' => strlen($binary), 'data' => base64_encode($binary),
            'artifacts' => array_keys($artifacts), 'diagnostics' => $diagnostics], $runProgram);
    } finally {
        while (ob_get_level() > $baseLevel) {
            ob_end_clean();
        }
        // Close resources left open by the procedural converter after an exception (notably on Windows).
        foreach (get_resources('stream') as $resource) {
            $uri = stream_get_meta_data($resource)['uri'] ?? '';
            if (strpos($uri, $directory.DIRECTORY_SEPARATOR) === 0) {
                fclose($resource);
            }
        }
        if ($previousDirectory !== false) {
            chdir($previousDirectory);
        }
        editorRemoveDirectory($directory);
        $GLOBALS['parseOptions'] = null;
        $GLOBALS['basicLines'] = [];
    }
}
