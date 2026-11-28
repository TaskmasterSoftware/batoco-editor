const escapeHTML = value => value.replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

const regexEscape = value => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Vocabulary is supplied by PHP from the converter; this is presentation, not a BASIC parser. */
export function createLanguage(machine) {
  const keywords = Array.isArray(machine?.keywords) ? machine.keywords : [];
  const directives = Array.isArray(machine?.directives) ? machine.directives : [];
  const vocabulary = keywords.filter(word => typeof word === "string" && word.length)
    .sort((a, b) => b.length - a.length);
  const matcher = vocabulary.length
    ? new RegExp(`(?:${vocabulary.map(regexEscape).join("|")})`, "iy") : null;
  const directiveSet = new Set(directives.map(value => value.toLowerCase()));

  function completionContext(source, cursor) {
    const beforeCursor = source.slice(0, cursor);
    const lineStart = beforeCursor.lastIndexOf("\n") + 1;
    const line = beforeCursor.slice(lineStart);
    if (/^\s*#/.test(line) || /^\s*@[\w$]+\s*:/.test(line)) return null;

    const fragment = line.match(/[A-Za-z][A-Za-z0-9_$]*$/)?.[0] || "";
    const from = cursor - fragment.length;
    if (source[from - 1] === "@") return null;

    let inString = false;
    let inData = false;
    for (let index = 0; index < line.length - fragment.length;) {
      const char = line[index];
      if (inString) {
        if (char === '"') {
          if (line[index + 1] === '"') index += 2;
          else { inString = false; index++; }
        } else {
          index++;
        }
        continue;
      }
      if (char === '"') {
        inString = true;
        index++;
        continue;
      }
      if (inData) {
        if (char === ":") inData = false;
        index++;
        continue;
      }
      const token = line.slice(index).match(/^[A-Za-z][A-Za-z0-9_$]*/)?.[0];
      if (token && !/[A-Za-z0-9_$]/.test(line[index + token.length] || "")) {
        const upper = token.toUpperCase();
        if (upper === "REM") return null;
        if (upper === "DATA") inData = true;
        index += token.length;
        continue;
      }
      index++;
    }
    if (inString || inData) return null;
    return { from, to: cursor, fragment };
  }

  function complete(source, cursor, { explicit = false, limit = 8 } = {}) {
    const context = completionContext(source, cursor);
    if (!context || (!context.fragment && !explicit)) return null;
    const prefix = context.fragment.toUpperCase();
    const items = keywords
      .filter(word => typeof word === "string" && word.length && !/[\r\n]/.test(word))
      .filter(word => word.toUpperCase().startsWith(prefix) && word.toUpperCase() !== prefix)
      .sort((a, b) => a.localeCompare(b))
      .slice(0, limit);
    return items.length ? { ...context, items } : null;
  }

  function highlightLine(line) {
    const directive = line.match(/^(\s*#!)([a-z-]+)(:.*)?$/i);
    if (directive) {
      const className = directiveSet.has(directive[2].toLowerCase()) ? "token-directive" : "token-invalid";
      return `${escapeHTML(directive[1])}<span class="${className}">${escapeHTML(directive[2])}</span>${escapeHTML(directive[3] || "")}`;
    }
    if (/^\s*#/.test(line)) return `<span class="token-comment">${escapeHTML(line)}</span>`;
    let cursor = 0;
    let result = "";
    let inData = false;
    while (cursor < line.length) {
      if (line[cursor] === '"') {
        const start = cursor++;
        while (cursor < line.length) {
          if (line[cursor++] === '"') {
            if (line[cursor] === '"') { cursor++; continue; }
            break;
          }
        }
        result += `<span class="token-string">${escapeHTML(line.slice(start, cursor))}</span>`;
        continue;
      }
      if (inData) {
        if (line[cursor] === ":") inData = false;
        result += escapeHTML(line[cursor++]);
        continue;
      }
      const leftBoundary = cursor === 0 || !/[A-Za-z0-9_$]/.test(line[cursor - 1]);
      const number = leftBoundary && line.slice(cursor).match(/^\d+(?:\.\d*)?(?:[eE][+-]?\d+)?/);
      if (number) {
        result += `<span class="token-number">${escapeHTML(number[0])}</span>`;
        cursor += number[0].length;
        continue;
      }
      let token = null;
      if (matcher && leftBoundary) {
        matcher.lastIndex = cursor;
        token = matcher.exec(line)?.[0] || null;
        if (token && /[A-Za-z0-9_$]$/.test(token) && /[A-Za-z0-9_$]/.test(line[cursor + token.length] || "")) token = null;
      }
      if (token) {
        result += `<span class="token-keyword">${escapeHTML(token)}</span>`;
        cursor += token.length;
        if (token.toUpperCase() === "REM") {
          result += `<span class="token-comment">${escapeHTML(line.slice(cursor))}</span>`;
          break;
        }
        if (token.toUpperCase() === "DATA") inData = true;
        continue;
      }
      result += escapeHTML(line[cursor++]);
    }
    return result || " ";
  }
  return {
    keywords,
    directives,
    complete,
    highlight: source => source.split("\n").map(highlightLine).join("\n")
  };
}
