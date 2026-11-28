const API_BASE = "api.php";

async function readJSON(response) {
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error(`The local server returned an unreadable response (${response.status}).`);
  }
  return { payload, response };
}

export async function loadCatalog(signal) {
  const response = await fetch(`${API_BASE}?action=catalog`, {
    method: "GET",
    headers: { Accept: "application/json" },
    credentials: "same-origin",
    cache: "no-store",
    signal
  });
  const { payload } = await readJSON(response);
  if (!response.ok) throw new Error(payload?.error || `Catalog request failed (${response.status}).`);
  if (!payload || !Array.isArray(payload.machines) || !payload.machines.length) {
    throw new Error("The local catalog contains no supported machines.");
  }
  return payload;
}

export async function convertProgram({ catalog, source, machine, format, filename, tapeName, labels, signal }) {
  const response = await fetch(`${API_BASE}?action=convert`, {
    method: "POST",
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      "Accept": "application/json",
      "X-CSRF-Token": catalog.csrfToken || ""
    },
    body: JSON.stringify({ source, machine, format, filename, tapeName, labels }),
    signal
  });
  const { payload } = await readJSON(response);
  if (!response.ok || payload?.ok !== true) {
    const error = new Error(payload?.error || `Build failed (${response.status}).`);
    error.diagnostics = Array.isArray(payload?.diagnostics) ? payload.diagnostics : [];
    throw error;
  }
  return payload;
}

export function downloadBase64(payload) {
  const raw = atob(payload.data);
  const bytes = new Uint8Array(raw.length);
  for (let index = 0; index < raw.length; index++) bytes[index] = raw.charCodeAt(index);
  const blob = new Blob([bytes], { type: payload.mime || "application/octet-stream" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = payload.filename || "program.bin";
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadText(text, filename) {
  const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename || "untitled.bas";
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
