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

/** No user-supplied path, PHP code or command is evaluated or executed. */
function editorConvert(array $request): array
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
    $nameLimit = $isD64 ? 16 : 10;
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
        $defaultExtension = ['SPECTRUM' => 'tap', 'TIMEX' => 'tap', 'C64' => 'prg',
            'VIC20' => 'prg', 'PET' => 'prg', 'CBM' => 'prg', 'PLUS4' => 'prg', 'C128' => 'prg',
            'PLUS3' => 'bas', 'NEXT' => 'bas', 'ZX80' => 'o'][$machine['id']] ?? 'p';
        if ($isD64) {
            $defaultExtension = 'd64';
        }
        $output = $directory.DIRECTORY_SEPARATOR.'output.'.$defaultExtension;
        $args = ['batoco.php', $input, '-m', $machine['id'], '-o', $output];
        if ($tapeName !== '' && (!$isCommodore || $isD64)) {
            array_push($args, '-n', $tapeName);
        }
        $flags = ['tzx' => '-z', 'wav' => '-w', 'd64' => '-d', 'raw' => '-r'];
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
        $finalOutput = $GLOBALS['parseOptions']->outputFilename;
        if (dirname($finalOutput) !== $directory || !is_file($finalOutput)) {
            throw new RuntimeException('The converter did not produce an output file.');
        }
        clearstatcache(true, $finalOutput);
        if (filesize($finalOutput) > 64 * 1024 * 1024) {
            throw new LengthException('Generated output exceeds the 64 MiB download limit.');
        }
        $binary = file_get_contents($finalOutput);
        if ($binary === false || $binary === '') {
            throw new RuntimeException('The converter returned an empty output file.');
        }
        return ['ok' => true, 'filename' => $stem.'.'.$format['extension'],
            'mime' => $format['id'] === 'wav' ? 'audio/wav' : 'application/octet-stream',
            'bytes' => strlen($binary), 'data' => base64_encode($binary), 'diagnostics' => $diagnostics];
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
