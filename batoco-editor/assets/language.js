import { activeSourceLines } from "./syntax-rules.js";

const escapeHTML = value => value.replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

const regexEscape = value => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

const statementWords = new Set([
  "BEEP", "BORDER", "CALL", "CAT", "CIRCLE", "CLEAR", "CLOSE", "CLOSE#", "CLS",
  "CMD", "CONT", "CONTINUE", "COPY", "CLR", "DATA", "DEF", "DEF FN", "DIM",
  "DRAW", "END", "ERASE", "FAST", "FOR", "FORMAT", "GET", "GO", "GO SUB",
  "GO TO", "GOSUB", "GOTO", "IF", "INPUT", "INPUT#", "LET", "LINE", "LIST",
  "LLIST", "LOAD", "LPRINT", "MERGE", "MOVE", "MUSIC", "NEW", "NEXT", "NOBEEP",
  "ON", "OPEN", "OPEN#", "OUT", "PAUSE", "PLOT", "POKE", "PRINT", "PRINT#",
  "RANDOMISE", "RANDOMIZE", "RAND", "READ", "REM", "RESET", "RESTORE", "RETURN",
  "RUN", "SAVE", "SCROLL", "SLOW", "SOUND", "STOP", "SYS", "TEMPO", "UNPLOT",
  "VERIFY", "WAIT"
]);

const expressionWords = new Set([
  "ABS", "ACS", "ASC", "ASN", "AT", "ATN", "ATTR", "BIN", "CHR$", "CODE", "COS",
  "EXP", "FN", "FRE", "FREE", "IN", "INKEY$", "INT", "LEN", "LEFT$", "LN", "LOG",
  "MID$", "NOT", "PEEK", "PI", "POINT", "POS", "RIGHT$", "RND", "SGN", "SIN",
  "SQR", "SQN", "STICK", "STR$", "TAN", "USR", "VAL", "VAL$", "SCREEN$", "TAB",
  "TAB(", "SPC("
]);

function completionKind(beforeFragment) {
  // Skip an optional line number, then isolate the current colon-delimited statement.
  let text = beforeFragment.replace(/^\s*\d+\s*/, "");
  let statementStart = 0;
  let inString = false;
  let inData = false;
  for (let index = 0; index < text.length;) {
    const char = text[index];
    if (inString) {
      if (char === '"') {
        if (text[index + 1] === '"') index += 2;
        else { inString = false; index++; }
      } else index++;
      continue;
    }
    if (char === '"') {
      inString = true;
      index++;
      continue;
    }
    const token = text.slice(index).match(/^[A-Za-z][A-Za-z0-9_$#]*/)?.[0];
    if (token && !/[A-Za-z0-9_$#]/.test(text[index + token.length] || "")) {
      const upper = token.toUpperCase();
      if (upper === "REM") return null;
      if (upper === "DATA") inData = true;
      index += token.length;
      continue;
    }
    if (char === ":") {
      inData = false;
      statementStart = index + 1;
    }
    index++;
  }
  if (inString || inData) return null;

  const statement = text.slice(statementStart).trim();
  if (!statement || /(?:^|\s)(?:THEN|ELSE)\s*$/i.test(statement)) return "statement";
  const upper = statement.toUpperCase();
  const firstWord = upper.match(/^[A-Z][A-Z0-9_$#]*/)?.[0];
  if (firstWord === "THEN" || firstWord === "ELSE") return "statement";

  // These common statements accept an expression immediately after their keyword.
  const expressionCommand = upper.match(/^(PRINT#|INPUT#|LPRINT|PRINT|INPUT|READ|LET|IF)(?=\s|$)/)?.[0];
  if (expressionCommand) {
    const rest = upper.slice(expressionCommand.length).trim();
    if (!rest || /[=<>+\-*/^,(]\s*$/.test(rest)) return "expression";
  }
  if (/[=<>+\-*/^,(]\s*$/.test(upper)) return "expression";
  if (/^(?:THEN|ELSE)\b/i.test(upper)) return "statement";

  // After a recognized statement with arguments, only constrain unambiguous
  // expression positions; line numbers, device syntax and other forms fall back.
  if (/^(?:PRINT|LPRINT|LET|IF|INPUT|READ)\s*$/i.test(upper)) return "expression";
  if (/^(?:GO\s+TO|GO\s+SUB|GOTO|GOSUB|ON|FOR|NEXT|DIM|POKE|OUT|BEEP|PLOT|DRAW|CIRCLE|RANDOMIZE|RANDOMISE|PAUSE|BORDER|INK|PAPER)\b/i.test(upper)) {
    return /(?:=|TO|STEP)\s*$/i.test(upper) ? "expression" : null;
  }
  if (firstWord && statementWords.has(firstWord)) return null;
  return null;
}

/** Converter vocabulary plus limited, conservative context hints; not a BASIC parser. */
export function createLanguage(machine) {
  const keywords = Array.isArray(machine?.keywords) ? machine.keywords : [];
  // The older statement/expression hints only describe the original dialects.
  // Do not hide new-family vocabulary merely because it is absent from those hints.
  const useLegacyContextHints = !["Acorn", "MSX", "Oric", "Atari", "Amstrad"].includes(machine?.family);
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
    const kind = completionKind(line.slice(0, line.length - fragment.length));
    return { from, to: cursor, fragment, kind };
  }

  function complete(source, cursor, { explicit = false, limit = 8 } = {}) {
    const context = completionContext(source, cursor);
    if (!context || (!context.fragment && !explicit)) return null;
    const prefix = context.fragment.toUpperCase();
    const candidates = keywords.filter(word => typeof word === "string" && word.length)
      .filter(word => !useLegacyContextHints ? true : context.kind === "statement"
      ? statementWords.has(word.toUpperCase().replace(/\s+#$/, "#"))
      : context.kind === "expression"
        ? expressionWords.has(word.toUpperCase())
        : true);
    const items = candidates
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
    highlight: (source, errorLines = new Set()) => {
      const inactiveLines = machine?.id
        ? new Set(activeSourceLines(source, machine).inactiveLines)
        : new Set();
      return source.split("\n").map((line, index) => {
        const content = highlightLine(line);
        const highlightedContent = inactiveLines.has(index + 1)
          ? `<span class="inactive-machine-line">${content}</span>`
          : content;
        return errorLines.has(index + 1)
          ? `<span class="syntax-error-line">${highlightedContent}</span>`
          : highlightedContent;
      }).join("\n");
    }
  };
}
