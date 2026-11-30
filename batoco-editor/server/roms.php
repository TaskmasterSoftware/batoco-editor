<?php
declare(strict_types=1);

function editorRomDirectory(): string
{
    $directory = realpath(__DIR__.'/../roms');
    if ($directory === false || !is_dir($directory)) {
        throw new RuntimeException('The roms folder is missing. Restore it from the editor download.');
    }
    return $directory;
}

function editorRomFilename(string $filename): bool
{
    return preg_match('/^[a-z0-9][a-z0-9_-]{0,63}\.(?:rom|bin)$/iD', $filename) === 1;
}

function editorRomRoles(): array
{
    return [
        'bbcbos12' => ['machine' => 'bbc-model-b', 'bytes' => 16384, 'aliases' => ['os12']],
        'bbcbbasic2' => ['machine' => 'bbc-model-b', 'bytes' => 16384, 'aliases' => ['basic2']],
        'bbcmastermos320' => ['machine' => 'bbc-master-128', 'bytes' => 16384, 'aliases' => ['mos320']],
        'bbcmasterterminal' => ['machine' => 'bbc-master-128', 'bytes' => 16384, 'aliases' => ['terminal']],
        'bbcmasterbasic4' => ['machine' => 'bbc-master-128', 'bytes' => 16384, 'aliases' => ['basic4']],
        'bbcmasterdfs' => ['machine' => 'bbc-master-128', 'bytes' => 16384, 'aliases' => ['dfs']],
        'electronos' => ['machine' => 'electron', 'bytes' => 16384, 'aliases' => ['os', 'electron-os']],
        'electronbasic2' => ['machine' => 'electron', 'bytes' => 16384, 'aliases' => ['basic', 'basic2', 'electron-basic2']],
        'spectrum48' => ['machine' => 'spectrum48', 'bytes' => 16384, 'aliases' => ['rom', 'spectrum', 'spectrum48', 'spectrum-48', '48']],
        'c64basic' => ['machine' => 'c64', 'bytes' => 8192, 'aliases' => ['basic']],
        'c64kernal' => ['machine' => 'c64', 'bytes' => 8192, 'aliases' => ['kernal']],
        'c64characters' => ['machine' => 'c64', 'bytes' => 4096, 'aliases' => ['characters', 'character', 'chargen']],
        'vic20basic' => ['machine' => 'vic20', 'bytes' => 8192, 'aliases' => ['basic']],
        'vic20kernal' => ['machine' => 'vic20', 'bytes' => 8192, 'aliases' => ['kernal']],
        'vic20characters' => ['machine' => 'vic20', 'bytes' => 4096, 'aliases' => ['characters', 'character', 'chargen']],
        'plus4kernal' => ['machine' => 'plus4', 'bytes' => 16384, 'aliases' => ['kernal']],
        'plus4basic' => ['machine' => 'plus4', 'bytes' => 16384, 'aliases' => ['basic']],
        'plus4functionlow' => ['machine' => 'plus4', 'bytes' => 16384, 'aliases' => ['functionlow', 'function-low', 'low']],
        'plus4functionhigh' => ['machine' => 'plus4', 'bytes' => 16384, 'aliases' => ['functionhigh', 'function-high', 'high']],
        'c128basiclow' => ['machine' => 'c128', 'bytes' => 16384, 'aliases' => ['basiclow', 'basic-low']],
        'c128basichigh' => ['machine' => 'c128', 'bytes' => 16384, 'aliases' => ['basichigh', 'basic-high']],
        'c128kernal' => ['machine' => 'c128', 'bytes' => 16384, 'aliases' => ['kernal']],
        'c128characters' => ['machine' => 'c128', 'bytes' => 8192, 'aliases' => ['characters', 'character', 'chargen']],
        'c128c64basic' => ['machine' => 'c128', 'bytes' => 8192, 'aliases' => ['c64basic', 'c64-basic']],
        'c128c64kernal' => ['machine' => 'c128', 'bytes' => 8192, 'aliases' => ['c64kernal', 'c64-kernal']],
        'zx80' => ['machine' => 'zx80', 'bytes' => 4096, 'aliases' => ['rom']],
        'zx81' => ['machine' => 'zx81', 'bytes' => 8192, 'aliases' => ['rom']],
        'plus3editor' => ['machine' => 'spectrum-plus3', 'bytes' => 16384, 'aliases' => ['editor', 'rom0']],
        'plus3syntax' => ['machine' => 'spectrum-plus3', 'bytes' => 16384, 'aliases' => ['syntax', 'rom1']],
        'plus3dos' => ['machine' => 'spectrum-plus3', 'bytes' => 16384, 'aliases' => ['dos', 'rom2']],
        'plus3basic' => ['machine' => 'spectrum-plus3', 'bytes' => 16384, 'aliases' => ['basic', 'rom3']],
        'timex2068home' => ['machine' => 'timex2068', 'bytes' => 16384, 'aliases' => ['home']],
        'timex2068exrom' => ['machine' => 'timex2068', 'bytes' => 8192, 'aliases' => ['exrom']],
        'tc2048' => ['machine' => 'tc2048', 'bytes' => 16384, 'aliases' => ['rom', 'tc2048']],
        'ts1500' => ['machine' => 'ts1500', 'bytes' => 8192, 'aliases' => ['rom', 'ts1500']],
        'tk85' => ['machine' => 'tk85', 'bytes' => 10240, 'aliases' => ['rom', 'tk85']],
        'tk90' => ['machine' => 'tk90', 'bytes' => 16384, 'aliases' => ['rom', 'tk90', 'tk90x']],
        'tk95' => ['machine' => 'tk95', 'bytes' => 16384, 'aliases' => ['rom', 'tk95']],
        'lambda1' => ['machine' => 'lambda1', 'bytes' => 8192, 'aliases' => ['rom', 'basic', 'lambda8300']],
        'lambda1characters' => ['machine' => 'lambda1', 'bytes' => 512, 'aliases' => ['characters', 'charset', 'lambda8300characterset']],
        'lambda2' => ['machine' => 'lambda2', 'bytes' => 8192, 'aliases' => ['rom', 'basic', 'lambda8300colour']],
        'lambda2characters' => ['machine' => 'lambda2', 'bytes' => 512, 'aliases' => ['characters', 'charset', 'lambda8300characterset']],
        'nf300' => ['machine' => 'nf300', 'bytes' => 8192, 'aliases' => ['rom']],
        'cpc464os' => ['machine' => 'cpc464', 'bytes' => 16384, 'aliases' => ['os']],
        'cpc464basic' => ['machine' => 'cpc464', 'bytes' => 16384, 'aliases' => ['basic']],
        'cpc664os' => ['machine' => 'cpc664', 'bytes' => 16384, 'aliases' => ['os']],
        'cpc664basic' => ['machine' => 'cpc664', 'bytes' => 16384, 'aliases' => ['basic']],
        'cpc664amsdos' => ['machine' => 'cpc664', 'bytes' => 16384, 'aliases' => ['amsdos']],
        'cpc6128os' => ['machine' => 'cpc6128', 'bytes' => 16384, 'aliases' => ['os']],
        'cpc6128basic' => ['machine' => 'cpc6128', 'bytes' => 16384, 'aliases' => ['basic']],
        'cpc6128amsdos' => ['machine' => 'cpc6128', 'bytes' => 16384, 'aliases' => ['amsdos']],
    ];
}

function editorRomRoleInfo(string $role): array
{
    $roles = editorRomRoles();
    if (!isset($roles[$role])) throw new InvalidArgumentException('Choose a supported firmware role.');
    return $roles[$role] + ['role' => $role];
}

function editorRomRoleMatches(string $filename, array $info): bool
{
    $machineRoles = array_filter(editorRomRoles(), function ($candidate) use ($info) {
        return $candidate['machine'] === $info['machine'];
    });
    if (count($machineRoles) === 1) return true;
    $stem = strtolower(pathinfo($filename, PATHINFO_FILENAME));
    foreach (array_merge($info['aliases'], [$info['role']]) as $alias) {
        $alias = strtolower($alias);
        if ($stem === $alias || strpos($stem, $alias.'-') === 0 || strpos($stem, $alias.'_') === 0) {
            return true;
        }
    }
    return false;
}

function editorRomPath(string $machine, string $filename, bool $create = false): string
{
    $knownMachines = array_unique(array_column(editorRomRoles(), 'machine'));
    if (!in_array($machine, $knownMachines, true) || !editorRomFilename($filename)) {
        throw new InvalidArgumentException('Choose a saved ROM from its machine folder.');
    }
    $root = editorRomDirectory();
    $directory = $root.DIRECTORY_SEPARATOR.$machine;
    if (!is_dir($directory) && $create && !@mkdir($directory, 0775, true) && !is_dir($directory)) {
        throw new RuntimeException('The machine ROM folder could not be created. Check PHP folder permissions.');
    }
    if (is_link($directory)) throw new RuntimeException('Symbolic links are not allowed in the ROM folders.');
    $resolvedDirectory = realpath($directory);
    if ($resolvedDirectory === false || dirname($resolvedDirectory) !== $root || !is_dir($resolvedDirectory)) {
        throw new InvalidArgumentException('That machine ROM folder is not available.');
    }
    return $resolvedDirectory.DIRECTORY_SEPARATOR.$filename;
}

function editorRomEntries(?string $role = null): array
{
    $roles = editorRomRoles();
    if ($role !== null && !isset($roles[$role])) throw new InvalidArgumentException('Choose a supported firmware role.');
    $root = editorRomDirectory();
    $roms = [];
    foreach ($roles as $roleId => $info) {
        if ($role !== null && $role !== $roleId) continue;
        $info['role'] = $roleId;
        $directory = $root.DIRECTORY_SEPARATOR.$info['machine'];
        if (is_link($directory) || !is_dir($directory)) continue;
        foreach (scandir($directory) ?: [] as $filename) {
            if (!editorRomFilename($filename) || !editorRomRoleMatches($filename, $info)) continue;
            $path = editorRomPath($info['machine'], $filename);
            if (is_link($path) || !is_file($path) || filesize($path) !== $info['bytes']) continue;
            $roms[] = [
                'filename' => $filename, 'file' => $info['machine'].'/'.$filename,
                'machine' => $info['machine'], 'role' => $roleId, 'bytes' => $info['bytes'],
            ];
        }
    }
    usort($roms, function ($a, $b) { return strnatcasecmp($a['filename'], $b['filename']); });
    return $roms;
}

function editorListRoms(?string $role = null): array
{
    if ($role !== null) return editorRomEntries($role);
    $roms = [];
    foreach (array_keys(editorRomRoles()) as $roleId) {
        $roms = array_merge($roms, editorRomEntries($roleId));
    }
    return $roms;
}

function editorManageRomEntries(): array
{
    $roles = editorRomRoles();
    $root = editorRomDirectory();
    $roms = [];
    foreach ($roles as $roleId => $info) {
        $info['role'] = $roleId;
        $directory = $root.DIRECTORY_SEPARATOR.$info['machine'];
        if (is_link($directory) || !is_dir($directory)) continue;
        foreach (scandir($directory) ?: [] as $filename) {
            if (!editorRomFilename($filename) || !editorRomRoleMatches($filename, $info)) continue;
            $path = editorRomPath($info['machine'], $filename);
            if (is_link($path) || !is_file($path)) continue;
            $size = filesize($path);
            if ($size === false) continue;
            $roms[] = [
                'filename' => $filename,
                'file' => $info['machine'].'/'.$filename,
                'machine' => $info['machine'],
                'role' => $roleId,
                'bytes' => $size,
                'expectedBytes' => $info['bytes'],
            ];
        }
    }
    usort($roms, function ($a, $b) {
        $machine = strnatcasecmp($a['machine'], $b['machine']);
        if ($machine !== 0) return $machine;
        $role = strnatcasecmp($a['role'], $b['role']);
        return $role !== 0 ? $role : strnatcasecmp($a['filename'], $b['filename']);
    });
    return $roms;
}

function editorCountRomFiles(): int
{
    $root = editorRomDirectory();
    $directories = array_unique(array_merge([$root], array_map(
        function ($machine) use ($root) { return $root.DIRECTORY_SEPARATOR.$machine; },
        array_column(editorRomRoles(), 'machine')
    )));
    $count = 0;
    foreach ($directories as $directory) {
        if (is_link($directory) || !is_dir($directory)) continue;
        foreach (scandir($directory) ?: [] as $filename) {
            if (!editorRomFilename($filename)) continue;
            $path = $directory.DIRECTORY_SEPARATOR.$filename;
            if (is_link($path) || !is_file($path)) continue;
            if (in_array(filesize($path), [512, 4096, 8192, 10240, 16384], true)) $count++;
        }
    }
    return $count;
}

function editorReadRom(string $file, ?string $role = null): array
{
    if ($role !== null) $info = editorRomRoleInfo($role);
    else $info = null;
    if (strpos($file, '/') !== false) {
        $parts = explode('/', $file);
        if (count($parts) !== 2) throw new InvalidArgumentException('Choose a ROM from its machine folder.');
        list($machine, $filename) = $parts;
        if ($info !== null && $machine !== $info['machine']) {
            throw new InvalidArgumentException('That ROM belongs to a different machine folder.');
        }
        $path = editorRomPath($machine, $filename);
        $resolved = realpath($path);
        $directory = realpath(dirname($path));
        if (is_link($path) || $resolved === false || $directory === false ||
            dirname($resolved) !== $directory || !is_file($resolved)) {
            throw new InvalidArgumentException('That ROM is not available in its machine folder.');
        }
    } else {
        if (!editorRomFilename($file)) throw new InvalidArgumentException('Choose a .rom or .bin file from the saved ROMs list.');
        if ($info !== null) {
            throw new InvalidArgumentException('Move this older ROM into its machine folder before selecting it.');
        }
        $root = editorRomDirectory();
        $resolved = realpath($root.DIRECTORY_SEPARATOR.$file);
        if (is_link($root.DIRECTORY_SEPARATOR.$file) || $resolved === false ||
            dirname($resolved) !== $root || !is_file($resolved)) {
            throw new InvalidArgumentException('That legacy ROM is not available.');
        }
        $filename = $file;
    }
    if ($info !== null && (!editorRomRoleMatches($filename, $info) ||
        filesize($resolved) !== $info['bytes'])) {
        throw new InvalidArgumentException('That file does not match the selected firmware role and size.');
    }
    $bytes = file_get_contents($resolved, false, null, 0, 16385);
    if ($bytes === false || !in_array(strlen($bytes), [512, 4096, 8192, 10240, 16384], true) ||
        ($info !== null && strlen($bytes) !== $info['bytes'])) {
        throw new InvalidArgumentException('A saved ROM must match the selected firmware role and size.');
    }
    return ['filename' => $file, 'bytes' => strlen($bytes), 'data' => base64_encode($bytes)];
}

function editorDeleteRom(string $file, string $role): array
{
    $info = editorRomRoleInfo($role);
    if (strpos($file, '/') === false || substr_count($file, '/') !== 1) {
        throw new InvalidArgumentException('Choose a saved ROM from its machine folder.');
    }
    list($machine, $filename) = explode('/', $file, 2);
    if ($machine !== $info['machine'] || !editorRomFilename($filename) ||
        !editorRomRoleMatches($filename, $info)) {
        throw new InvalidArgumentException('That ROM does not match the selected machine and firmware role.');
    }
    $path = editorRomPath($machine, $filename);
    $resolved = realpath($path);
    $directory = realpath(dirname($path));
    if (is_link($path) || $resolved === false || $directory === false ||
        dirname($resolved) !== $directory || !is_file($resolved)) {
        throw new InvalidArgumentException('That ROM is not available in its machine folder.');
    }
    if (!@unlink($resolved)) {
        throw new RuntimeException('The ROM could not be removed. Check PHP folder permissions.');
    }
    return ['file' => $file, 'machine' => $machine, 'role' => $role];
}

function editorRomStoredFilename(string $bytes, string $role, string $sourceName): string
{
    $info = editorRomRoleInfo($role);
    $stem = trim(preg_replace('/[^a-z0-9_-]+/i', '-', pathinfo($sourceName, PATHINFO_FILENAME)), '-_');
    // Preserve explicit CPC and BBC machine/role names within machine folders.
    $stem = (strpos($role, 'cpc') === 0 || strpos($role, 'bbcb') === 0 || strpos($role, 'bbcmaster') === 0)
        ? $role.'-'.substr($stem ?: 'firmware', 0, 20)
        : $info['aliases'][0].'-'.substr($stem ?: 'firmware', 0, 24);
    return $stem.'-'.substr(hash('sha256', $bytes), 0, 16).'.rom';
}

function editorStoreRomBytes(string $bytes, string $role, string $sourceName): array
{
    $info = editorRomRoleInfo($role);
    $requiredSize = $info['bytes'];
    if (strlen($bytes) !== $requiredSize) {
        throw new InvalidArgumentException('The selected '.$role.' firmware role requires exactly '.($requiredSize / 1024).' KiB.');
    }
    $filename = editorRomStoredFilename($bytes, $role, $sourceName);
    $path = editorRomPath($info['machine'], $filename, true);
    if (is_link($path)) throw new RuntimeException('Cannot save a ROM over a symbolic link.');
    if (is_file($path)) {
        $existing = file_get_contents($path);
        if ($existing === $bytes) {
            return [
                'filename' => $info['machine'].'/'.$filename, 'bytes' => $requiredSize,
                'data' => base64_encode($bytes), 'created' => false, 'path' => $path,
            ];
        }
        throw new RuntimeException('A different ROM already uses that saved filename.');
    }
    // Bound disk usage. No existing ROM is overwritten to make room.
    if (editorCountRomFiles() >= 32) {
        throw new LengthException('The ROM folders already contain 32 ROMs. Remove unused files before uploading another.');
    }
    $handle = @fopen($path, 'x+b');
    if ($handle === false) {
        throw new RuntimeException('ROM could not be saved. Check that PHP can write to the roms folder.');
    }
    try {
        if (fwrite($handle, $bytes) !== $requiredSize || !fflush($handle)) {
            throw new RuntimeException('The ROM could not be completely saved.');
        }
    } catch (Throwable $error) {
        fclose($handle);
        @unlink($path);
        throw $error;
    }
    fclose($handle);
    return [
        'filename' => $info['machine'].'/'.$filename, 'bytes' => $requiredSize,
        'data' => base64_encode($bytes), 'created' => true, 'path' => $path,
    ];
}

function editorSaveRom(array $upload, string $role = 'spectrum48'): array
{
    $info = editorRomRoleInfo($role);
    $requiredSize = $info['bytes'];
    if (!isset($upload['error']) || !is_int($upload['error']) || $upload['error'] !== UPLOAD_ERR_OK) {
        if (($upload['error'] ?? null) === UPLOAD_ERR_INI_SIZE || ($upload['error'] ?? null) === UPLOAD_ERR_FORM_SIZE) {
            throw new LengthException('PHP rejected the ROM upload as too large. Check upload_max_filesize and post_max_size in php.ini.');
        }
        throw new InvalidArgumentException('ROM upload failed. Choose a .rom or .bin file for the selected firmware role and try again.');
    }
    if (!isset($upload['name'], $upload['tmp_name']) ||
        !is_string($upload['name']) || !is_string($upload['tmp_name']) ||
        !is_uploaded_file($upload['tmp_name'])) {
        throw new InvalidArgumentException('Choose a ROM file to upload.');
    }
    $name = $upload['name'];
    if ((isset($upload['full_path']) && $upload['full_path'] !== $name) ||
        strpos($name, '/') !== false || strpos($name, '\\') !== false ||
        !in_array(strtolower(pathinfo($name, PATHINFO_EXTENSION)), ['rom', 'bin'], true)) {
        throw new InvalidArgumentException('Upload a .rom or .bin file, not a path or another file type.');
    }
    $bytes = file_get_contents($upload['tmp_name'], false, null, 0, 16385);
    if ($bytes === false || strlen($bytes) !== $requiredSize) {
        throw new InvalidArgumentException('The selected firmware role requires exactly '.($requiredSize / 1024).' KiB.');
    }
    $saved = editorStoreRomBytes($bytes, $role, $name);
    return ['filename' => $saved['filename'], 'bytes' => $saved['bytes'], 'data' => $saved['data']];
}

function editorArchiveRole(string $machine, string $filename): ?string
{
    $stem = strtolower(pathinfo($filename, PATHINFO_FILENAME));
    $matches = [];
    foreach (editorRomRoles() as $role => $info) {
        if ($info['machine'] !== $machine) continue;
        foreach (array_merge($info['aliases'], [$role]) as $alias) {
            $alias = strtolower($alias);
            if ($stem === $alias || strpos($stem, $alias.'-') === 0 || strpos($stem, $alias.'_') === 0) {
                $matches[$role] = true;
                break;
            }
        }
    }
    if (count($matches) > 1) {
        throw new InvalidArgumentException('The archive filename '.$machine.'/'.$filename.' matches more than one firmware role. Name it with one exact role.');
    }
    return $matches ? (string) array_key_first($matches) : null;
}

function editorImportRomArchive(array $upload): array
{
    if (!class_exists('ZipArchive')) {
        throw new RuntimeException('ZIP import needs PHP’s Zip extension (ZipArchive). Enable it in php.ini and restart Apache; no extra editor package is required.');
    }
    if (!isset($upload['error']) || !is_int($upload['error']) || $upload['error'] !== UPLOAD_ERR_OK) {
        if (($upload['error'] ?? null) === UPLOAD_ERR_INI_SIZE || ($upload['error'] ?? null) === UPLOAD_ERR_FORM_SIZE) {
            throw new LengthException('PHP rejected the ZIP upload as too large. The archive limit is 1 MiB; check upload_max_filesize and post_max_size in php.ini.');
        }
        throw new InvalidArgumentException('ZIP upload failed. Choose a local .zip archive and try again.');
    }
    if (!isset($upload['name'], $upload['tmp_name']) ||
        !is_string($upload['name']) || !is_string($upload['tmp_name']) ||
        !is_uploaded_file($upload['tmp_name'])) {
        throw new InvalidArgumentException('Choose a ZIP archive to import.');
    }
    if ((isset($upload['full_path']) && $upload['full_path'] !== $upload['name']) ||
        strpos($upload['name'], '/') !== false || strpos($upload['name'], '\\') !== false ||
        strtolower(pathinfo($upload['name'], PATHINFO_EXTENSION)) !== 'zip') {
        throw new InvalidArgumentException('Choose a .zip file, not a path or another file type.');
    }
    $archiveBytes = filesize($upload['tmp_name']);
    if ($archiveBytes === false || $archiveBytes > 1048576) {
        throw new LengthException('The ZIP archive must be no larger than 1 MiB.');
    }

    $zip = new ZipArchive();
    $opened = $zip->open($upload['tmp_name']);
    if ($opened !== true) throw new InvalidArgumentException('The selected file is not a readable ZIP archive.');
    $prepared = [];
    try {
        if ($zip->numFiles < 1 || $zip->numFiles > 64) {
            throw new LengthException('The ZIP archive must contain no more than 64 entries and at least one firmware image.');
        }
        $roles = editorRomRoles();
        $machines = array_unique(array_column($roles, 'machine'));
        $machineByName = [];
        foreach ($machines as $machine) $machineByName[strtolower($machine)] = $machine;
        $seenRoles = [];
        $fileCount = 0;

        for ($index = 0; $index < $zip->numFiles; $index++) {
            $entry = $zip->getNameIndex($index);
            $stat = $zip->statIndex($index);
            if (!is_string($entry) || !is_array($stat) || strpos($entry, "\0") !== false ||
                strpos($entry, '\\') !== false || strpos($entry, ':') !== false ||
                strpos($entry, '/') === 0) {
                throw new InvalidArgumentException('The ZIP contains an unsafe or unsupported path. Use machine/role.rom paths with no parent folder.');
            }
            if (substr($entry, -1) === '/') {
                $directory = substr($entry, 0, -1);
                if (strpos($directory, '/') !== false || !isset($machineByName[strtolower($directory)])) {
                    throw new InvalidArgumentException('The ZIP contains an unsupported folder path. Use only the machine folder and role filename.');
                }
                continue;
            }
            $fileCount++;
            if ($fileCount > 32) throw new LengthException('The ZIP may contain at most 32 firmware files.');
            $parts = explode('/', $entry);
            if (count($parts) !== 2 || $parts[0] === '' || $parts[1] === '' ||
                !isset($machineByName[strtolower($parts[0])]) || !editorRomFilename($parts[1])) {
                throw new InvalidArgumentException('Unsupported ZIP path “'.$entry.'”. Use exactly machine/role.rom or machine/role.bin, such as c64/basic.rom.');
            }
            $machine = $machineByName[strtolower($parts[0])];
            $role = editorArchiveRole($machine, $parts[1]);
            if ($role === null) {
                throw new InvalidArgumentException('The filename '.$entry.' does not identify a supported role for that machine. Use a role name such as c64/basic.rom or c64/kernal.rom.');
            }
            if (isset($seenRoles[$role])) {
                throw new InvalidArgumentException('The ZIP contains more than one file for '.$machine.' / '.$role.'. Keep only one image for each role.');
            }
            $seenRoles[$role] = true;
            $expectedSize = $roles[$role]['bytes'];
            if (!isset($stat['size']) || $stat['size'] !== $expectedSize) {
                throw new InvalidArgumentException($entry.' must be exactly '.($expectedSize / 1024).' KiB for '.$role.'.');
            }
            if (isset($stat['encryption_method']) && $stat['encryption_method'] !== ZipArchive::EM_NONE) {
                throw new InvalidArgumentException('Encrypted ZIP entries are not supported. Choose an unencrypted archive.');
            }
            if (method_exists($zip, 'getExternalAttributesIndex') &&
                $zip->getExternalAttributesIndex($index, $opsys, $attributes) &&
                defined('ZipArchive::OPSYS_UNIX') && $opsys === ZipArchive::OPSYS_UNIX) {
                $mode = ($attributes >> 16) & 0170000;
                if ($mode === 0120000) throw new InvalidArgumentException('Symbolic links are not allowed in the ZIP archive.');
            }
            $stream = $zip->getStream($entry);
            if ($stream === false) {
                throw new InvalidArgumentException('Could not open '.$entry.' from the ZIP archive.');
            }
            $bytes = stream_get_contents($stream, $expectedSize + 1);
            fclose($stream);
            if (!is_string($bytes) || strlen($bytes) !== $expectedSize) {
                throw new InvalidArgumentException('Could not read '.$entry.' as a complete '.$expectedSize.'-byte firmware image.');
            }
            $prepared[] = [
                'machine' => $machine, 'role' => $role, 'bytes' => $bytes,
                'sourceName' => $parts[1],
                'filename' => editorRomStoredFilename($bytes, $role, $parts[1]),
            ];
        }
        if ($fileCount < 1) throw new InvalidArgumentException('The ZIP archive contains no firmware files.');

        // Preflight names and capacity before writing anything, so malformed sets never partly import.
        $root = editorRomDirectory();
        $newCount = 0;
        foreach ($prepared as &$item) {
            $path = $root.DIRECTORY_SEPARATOR.$item['machine'].DIRECTORY_SEPARATOR.$item['filename'];
            if (is_link($path)) throw new RuntimeException('A saved firmware path is a symbolic link; remove it before importing.');
            if (file_exists($path)) {
                if (!is_file($path) || file_get_contents($path) !== $item['bytes']) {
                    throw new RuntimeException('A different saved image already uses '.$item['machine'].'/'.$item['filename'].'. No files were changed.');
                }
                $item['alreadyPresent'] = true;
            } else {
                $item['alreadyPresent'] = false;
                $newCount++;
            }
        }
        unset($item);
        if (editorCountRomFiles() + $newCount > 32) {
            throw new LengthException('Importing this set would exceed the 32-file ROM limit. Remove unused images first; no files were changed.');
        }

        $createdPaths = [];
        try {
            $results = [];
            foreach ($prepared as $item) {
                $saved = editorStoreRomBytes($item['bytes'], $item['role'], $item['sourceName']);
                if ($saved['created']) $createdPaths[] = $saved['path'];
                $results[] = [
                    'machine' => $item['machine'], 'role' => $item['role'],
                    'filename' => $saved['filename'], 'bytes' => $saved['bytes'],
                    'alreadyPresent' => !$saved['created'],
                ];
            }
        } catch (Throwable $error) {
            foreach ($createdPaths as $path) if (is_file($path) && !is_link($path)) @unlink($path);
            throw $error;
        }
        return ['files' => $results, 'imported' => count($results), 'alreadyPresent' => count(array_filter($results, function ($item) {
            return $item['alreadyPresent'];
        }))];
    } finally {
        $zip->close();
    }
}
