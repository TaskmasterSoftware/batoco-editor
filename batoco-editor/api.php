<?php
declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
ini_set('display_errors', '0');

function respond(array $data, int $status = 200): void
{
    http_response_code($status);
    echo json_encode($data, JSON_INVALID_UTF8_SUBSTITUTE | JSON_UNESCAPED_SLASHES);
    exit;
}

try {
    session_name('batoco_editor');
    session_start(['cookie_httponly' => true, 'cookie_samesite' => 'Strict',
        'use_strict_mode' => true]);
    if (!isset($_SESSION['csrf'])) {
        $_SESSION['csrf'] = bin2hex(random_bytes(32));
    }
    $token = $_SESSION['csrf'];
    session_write_close(); // Requests from the same browser must not block one another.
    $action = $_GET['action'] ?? '';
    if (!is_string($action)) {
        throw new InvalidArgumentException('Invalid action.');
    }
    if ($action === 'catalog') {
        if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET') {
            respond(['ok' => false, 'error' => 'Use GET to load machine metadata.'], 405);
        }
        require_once __DIR__.'/server/catalog.php';
        respond(editorCatalog() + ['csrfToken' => $token]);
    }
    if ($action === 'library') {
        if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET') {
            respond(['ok' => false, 'error' => 'Use GET to read BASIC library files.'], 405);
        }
        require_once __DIR__.'/server/library.php';
        if (array_key_exists('file', $_GET)) {
            if (!is_string($_GET['file'])) {
                throw new InvalidArgumentException('Choose a .bas file from the library.');
            }
            respond(['ok' => true, 'file' => editorReadLibraryFile($_GET['file'])]);
        }
        respond(['files' => editorListLibraryFiles()]);
    }
    if ($action === 'roms') {
        require_once __DIR__.'/server/roms.php';
        $method = $_SERVER['REQUEST_METHOD'] ?? '';
        if ($method === 'GET') {
            if (($_GET['manage'] ?? null) === '1') {
                respond(['ok' => true, 'roms' => editorManageRomEntries()]);
            }
            $role = $_GET['role'] ?? null;
            if ($role !== null && !is_string($role)) {
                throw new InvalidArgumentException('Choose a supported firmware role.');
            }
            if (array_key_exists('file', $_GET)) {
                if (!is_string($_GET['file'])) {
                    throw new InvalidArgumentException('Choose a saved ROM filename.');
                }
                respond(['ok' => true, 'rom' => editorReadRom($_GET['file'], $role)]);
            }
            respond(['ok' => true, 'roms' => editorListRoms($role)]);
        }
        if ($method === 'DELETE') {
            if (!hash_equals($token, $_SERVER['HTTP_X_CSRF_TOKEN'] ?? '')) {
                respond(['ok' => false, 'error' => 'Your editor session expired. Reload the page and try again.'], 403);
            }
            $file = $_GET['file'] ?? null;
            $role = $_GET['role'] ?? null;
            if (!is_string($file) || !is_string($role)) {
                throw new InvalidArgumentException('Choose a saved ROM and its firmware role to remove.');
            }
            respond(['ok' => true, 'deleted' => editorDeleteRom($file, $role)]);
        }
        if ($method !== 'POST') {
            respond(['ok' => false, 'error' => 'Use GET to list or read ROMs, POST to save or import firmware, or DELETE to remove one.'], 405);
        }
        if (!hash_equals($token, $_SERVER['HTTP_X_CSRF_TOKEN'] ?? '')) {
            respond(['ok' => false, 'error' => 'Your editor session expired. Reload the page and try again.'], 403);
        }
        if ((int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > 1100000) {
            throw new LengthException('The firmware upload is too large. ROM files must be at most 16 KiB; ZIP archives must be at most 1 MiB.');
        }
        if (array_key_exists('archive', $_FILES)) {
            respond(['ok' => true, 'import' => editorImportRomArchive($_FILES['archive'])]);
        }
        if ((int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > 20000) {
            throw new LengthException('The ROM upload is too large. Select a 16 KiB ROM.');
        }
        $upload = $_FILES['rom'] ?? null;
        if (!is_array($upload)) throw new InvalidArgumentException('Choose a ROM file to upload.');
        $role = $_POST['role'] ?? 'spectrum48';
        if (!is_string($role)) throw new InvalidArgumentException('Choose a supported firmware role.');
        respond(['ok' => true, 'rom' => editorSaveRom($upload, $role)]);
    }
    if ($action !== 'convert' && $action !== 'check') {
        respond(['ok' => false, 'error' => 'Unknown action.'], 404);
    }
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
        respond(['ok' => false, 'error' => 'Use POST to convert a program.'], 405);
    }
    if (!hash_equals($token, $_SERVER['HTTP_X_CSRF_TOKEN'] ?? '')) {
        respond(['ok' => false, 'error' => 'Your editor session expired. Reload the page and try again.'], 403);
    }
    if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json') {
        respond(['ok' => false, 'error' => 'Send the program as JSON.'], 415);
    }
    $body = file_get_contents('php://input', false, null, 0, 400001);
    if ($body === false || strlen($body) > 400000) {
        throw new LengthException('Request is too large.');
    }
    $request = json_decode($body, true, 32, JSON_THROW_ON_ERROR);
    if (!is_array($request)) {
        throw new InvalidArgumentException('Request must contain a program and target options.');
    }
    require_once __DIR__.'/server/conversion.php';
    set_time_limit(30);
    $result = editorConvert($request, $action === 'check');
    if ($action === 'check') {
        respond($result);
    }
    // Optional direct download for integrations; the IDE uses JSON to show diagnostics first.
    if (($_GET['download'] ?? '') === '1') {
        $binary = base64_decode($result['data'], true);
        header('Content-Type: '.$result['mime']);
        header('Content-Disposition: attachment; filename="'.$result['filename'].'"');
        header('Content-Length: '.strlen($binary));
        echo $binary;
        exit;
    }
    respond($result);
} catch (Throwable $error) {
    $status = $error instanceof LengthException ? 413 : 422;
    if ($error instanceof JsonException) {
        $message = 'The conversion request was not valid JSON.';
    } else {
        $message = $error->getMessage();
    }
    // Do not leak installation paths through legacy engine diagnostics.
    $message = preg_replace('~(?:[A-Za-z]:[\\\\/]|/)[^\r\n]*batoco-editor-[a-f0-9]+[^\s]*~', '[temporary file]', $message);
    respond(['ok' => false, 'error' => $message,
        'diagnostics' => [['level' => 'error', 'message' => $message]]], $status);
}
