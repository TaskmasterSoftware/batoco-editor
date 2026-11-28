<?php

$script = dirname(__DIR__).'/batoco-editor/engine/batoco.php';
$tempDir = sys_get_temp_dir().DIRECTORY_SEPARATOR.'batoco-wav-'.uniqid('', true);
if(!mkdir($tempDir))
    throw new RuntimeException("Unable to create temporary test directory.");

try
{
    $input = $tempDir.DIRECTORY_SEPARATOR.'program.bas';
    file_put_contents($input, "10 PRINT \"HELLO\"\n");

    $failedOutput = $tempDir.DIRECTORY_SEPARATOR.'cannot-open.tap';
    $failedWav = $tempDir.DIRECTORY_SEPARATOR.'cannot-open.wav';
    mkdir($failedWav);
    exec(escapeshellarg(PHP_BINARY).' '.escapeshellarg($script).' '.escapeshellarg($input).' -o '.escapeshellarg($failedOutput).' -w 2>&1', $failedLog, $failedStatus);
    if($failedStatus === 0)
        throw new RuntimeException("WAV conversion unexpectedly succeeded when its destination was a directory.");
    if(!is_file($failedOutput))
        throw new RuntimeException("The tape file was removed when WAV creation failed.");

    $successOutput = $tempDir.DIRECTORY_SEPARATOR.'successful.tap';
    exec(escapeshellarg(PHP_BINARY).' '.escapeshellarg($script).' '.escapeshellarg($input).' -o '.escapeshellarg($successOutput).' -w 2>&1', $successLog, $successStatus);
    $successWav = $tempDir.DIRECTORY_SEPARATOR.'successful.wav';
    if($successStatus !== 0 || !is_file($successWav))
        throw new RuntimeException("WAV conversion did not produce the requested output: ".implode("\n", $successLog));
    if(file_get_contents($successWav, false, null, 0, 4) !== 'RIFF')
        throw new RuntimeException("The output does not have a valid WAV header.");
    if(file_exists($successOutput))
        throw new RuntimeException("The source tape was not removed after successful WAV conversion.");

    echo "WAV output regression checks passed.\n";
}
finally
{
    foreach(glob($tempDir.DIRECTORY_SEPARATOR.'*') as $path)
    {
        if(is_dir($path))
            rmdir($path);
        else
            unlink($path);
    }
    rmdir($tempDir);
}
