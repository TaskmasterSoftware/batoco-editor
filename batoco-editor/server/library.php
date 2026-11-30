<?php
declare(strict_types=1);

require_once __DIR__.'/catalog.php';

function editorLibraryDirectory(): string
{
    $directory = realpath(__DIR__.'/../library');
    if ($directory === false || !is_dir($directory)) {
        throw new RuntimeException('The bundled BASIC library folder is not available.');
    }
    return $directory;
}

/** Walk library folders without following symbolic links. */
function editorScanLibrary(string $directory, string $prefix = ''): array
{
    $files = [];
    foreach (scandir($directory) ?: [] as $name) {
        if ($name === '.' || $name === '..' || $name[0] === '.') {
            continue;
        }
        $path = $directory.DIRECTORY_SEPARATOR.$name;
        if (is_link($path)) {
            continue;
        }
        if (is_dir($path)) {
            $files = array_merge($files, editorScanLibrary($path, $prefix.$name.'/'));
        } elseif (is_file($path) && strtolower(pathinfo($name, PATHINFO_EXTENSION)) === 'bas') {
            $files[] = $prefix.$name;
        }
    }
    return $files;
}

function editorListLibraryFiles(): array
{
    $directory = editorLibraryDirectory();
    $machineByFilename = [];
    $machineOrder = [];
    foreach (editorCatalog()['machines'] as $index => $machine) {
        $filename = strtolower($machine['id']).'.bas';
        $machineByFilename[$filename] = $machine;
        $machineOrder[$filename] = $index;
    }

    $files = [];
    foreach (editorScanLibrary($directory) as $filename) {
        $path = $directory.'/'.$filename;
        $machine = $machineByFilename[strtolower($filename)] ?? null;
        $title = $machine['name'] ?? ucwords(str_replace(['-', '_'], ' ',
            pathinfo($filename, PATHINFO_FILENAME)));
        $files[] = [
            'filename' => $filename,
            'title' => $title,
            'machine' => $machine['id'] ?? null,
            'bytes' => filesize($path) ?: 0,
            'order' => $machineOrder[strtolower($filename)] ?? PHP_INT_MAX,
        ];
    }
    usort($files, function ($left, $right) {
        return ($left['order'] <=> $right['order']) ?: strcasecmp($left['title'], $right['title']);
    });
    foreach ($files as &$file) {
        unset($file['order']);
    }
    unset($file);
    return $files;
}

function editorReadLibraryFile(string $filename): array
{
    if ($filename === '' || strpos($filename, '\\') !== false ||
        strpos($filename, "\0") !== false || in_array('..', explode('/', $filename), true)) {
        throw new InvalidArgumentException('Choose a .bas file from the library.');
    }
    $entry = null;
    foreach (editorListLibraryFiles() as $candidate) {
        if ($candidate['filename'] === $filename) {
            $entry = $candidate;
            break;
        }
    }
    if ($entry === null) {
        throw new InvalidArgumentException('That BASIC file is not available in the library.');
    }

    $directory = editorLibraryDirectory();
    $path = $directory.DIRECTORY_SEPARATOR.$filename;
    $resolvedPath = realpath($path);
    if ($resolvedPath === false ||
        strpos($resolvedPath, $directory.DIRECTORY_SEPARATOR) !== 0 || is_link($path)) {
        throw new InvalidArgumentException('That BASIC file is not available in the library.');
    }
    $size = filesize($resolvedPath);
    if ($size === false || $size > 65536) {
        throw new LengthException('That library file exceeds the 64 KiB editor limit.');
    }
    $source = file_get_contents($resolvedPath, false, null, 0, 65537);
    if ($source === false) {
        throw new RuntimeException('The selected library file could not be read.');
    }
    if (strpos($source, "\0") !== false) {
        throw new InvalidArgumentException('The selected library file is not BASIC text.');
    }
    if (strlen($source) > 65536) {
        throw new LengthException('That library file exceeds the 64 KiB editor limit.');
    }
    $entry['source'] = $source;
    return $entry;
}
