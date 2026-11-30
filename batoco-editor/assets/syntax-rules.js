/** Advisory rules, not a replacement for a machine's BASIC interpreter.
 * Vocabulary and subtype are supplied by the bundled converter's catalog.
 * More precise dialect rules can be added without changing build behaviour.
 */
export function activeSourceLines(text, target) {
  const physical = text.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").split("\n");
  const logical = [];
  for (let index = 0; index < physical.length; index++) {
    const start = index;
    let line = physical[index];
    while (line.trimEnd().endsWith("\\") && index + 1 < physical.length) {
      line = line.trimEnd().slice(0, -1) + physical[++index].trimStart();
    }
    logical.push({ line: start + 1, endLine: index + 1, logicalLine: logical.length + 1, text: line });
  }
  const active = [];
  const inactiveLines = [];
  const issues = [];
  let included = true;
  let block = null;
  for (const entry of logical) {
    const directive = entry.text.match(/^\s*#!(machine|machine-not|machine-sub-type|machine-not-sub-type|end-machine):(.*)$/i);
    if (directive) {
      const kind = directive[1].toLowerCase();
      if (kind === "end-machine") {
        if (!block) issues.push({ sourceLine: entry.line, message: "This end-machine has no matching machine block." });
        block = null;
        included = true;
        continue;
      }
      if (block) issues.push({ sourceLine: entry.line, message: "Machine blocks cannot be nested." });
      block = entry;
      const values = directive[2].split(",").map(value => value.trim().toUpperCase());
      const matches = kind.endsWith("sub-type")
        ? values.includes(String(target.subMachine || target.id).toUpperCase())
        : values.includes(target.id.toUpperCase());
      included = kind === "machine" || kind === "machine-sub-type" ? matches : !matches;
      continue;
    }
    if (!included) {
      for (let sourceLine = entry.line; sourceLine <= entry.endLine; sourceLine++) {
        inactiveLines.push(sourceLine);
      }
    }
    if (included && entry.text.trim() && !/^\s*#/.test(entry.text)) active.push(entry);
  }
  if (block) issues.push({ sourceLine: block.line, message: "This machine block needs #!end-machine:." });
  return { active, inactiveLines, logical, issues };
}

// Blank strings, REM comments and DATA payloads before examining punctuation.
// Keep a placeholder for strings so PRINT "text" still has an operand.
function statements(text, apostropheComments) {
  const result = [];
  let code = "";
  let quoted = false;
  let data = false;
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (quoted) {
      if (char === '"' && text[i + 1] === '"') { i++; continue; }
      if (char === '"') quoted = false;
      continue;
    }
    if (char === '"') { quoted = true; code += data ? "" : "?"; continue; }
    if (apostropheComments && char === "'") break;
    if (char === ":") {
      result.push({ code, data });
      code = "";
      data = false;
      continue;
    }
    if (data) continue;
    const boundary = i === 0 || !/[A-Za-z0-9_$]/.test(text[i - 1]);
    if (boundary && /^REM(?=$|[^A-Za-z_])/i.test(text.slice(i))) break;
    if (boundary && /^DATA(?=$|[^A-Za-z_])/i.test(text.slice(i))) {
      code += "DATA";
      data = true;
      i += 3;
      continue;
    }
    code += char;
  }
  result.push({ code, data });
  return { statements: result, unclosedString: quoted };
}

function jumpDestinationWarnings(active, labelsMode, target) {
  const lineNumbers = new Set();
  const labels = new Set();
  const codeLines = [];
  for (const entry of active) {
    const text = entry.text.trim();
    const label = text.match(/^@([A-Z][A-Z0-9]*):/i);
    if (label) labels.add(label[1].toUpperCase());
    const numbered = text.match(/^(\d+)\s*/);
    if (numbered) lineNumbers.add(Number(numbered[1]));
    let code = text.slice(numbered?.[0].length || 0);
    if (labelsMode) code = code.replace(/^@[A-Z][A-Z0-9]*:\s*/i, "");
    codeLines.push({ entry, code });
  }

  const keywords = new Set((target.keywords || []).map(word => word.trim().toUpperCase()));
  const controls = [
    ...(keywords.has("GOTO") ? ["GOTO"] : []),
    ...(keywords.has("GO TO") ? ["GO\\s+TO"] : []),
    ...(keywords.has("GOSUB") ? ["GOSUB"] : []),
    ...(keywords.has("GO SUB") ? ["GO\\s+SUB"] : [])
  ];
  if (!controls.length) return [];
  const controlPattern = new RegExp(`^(?:${controls.join("|")})\\b\\s*(.*)$`, "i");
  const warnings = [];
  const reported = new Set();
  const checkDestination = (entry, operand, command) => {
    const value = operand.trim().toUpperCase();
    if (labelsMode) {
      const reference = value.match(/^@([A-Z][A-Z0-9]*)$/);
      if (reference && !labels.has(reference[1])) {
        const key = `${entry.line}:${reference[1]}`;
        if (!reported.has(key)) {
          reported.add(key);
          warnings.push({
            sourceLine: entry.line,
            kind: "semantic-warning",
            message: `Possible missing ${command} destination @${reference[1]}; no active label has that name.`
          });
        }
      }
      return;
    }
    if (!/^\d+$/.test(value)) return; // Computed or otherwise non-literal destination.
    const number = Number(value);
    if (lineNumbers.has(number)) return;
    const key = `${entry.line}:${number}`;
    if (!reported.has(key)) {
      reported.add(key);
      warnings.push({
        sourceLine: entry.line,
        kind: "semantic-warning",
        message: `Possible missing ${command} destination ${number}; no active line has that number.`
      });
    }
  };
  const scan = (entry, statement) => {
    const text = statement.trim();
    const direct = text.match(controlPattern);
    if (direct) {
      const command = direct[0].match(/^(GOTO|GO\s+TO|GOSUB|GO\s+SUB)\b/i)?.[1]
        .toUpperCase().replace(/\s+/g, " ") || "jump";
      checkDestination(entry, direct[1], command);
      return;
    }
    // CPC BASIC uses line zero to disable its ON ERROR trap.
    if (/^ON\s+ERROR\s+(?:GOTO|GO\s+TO)\s+0$/i.test(text)) return;
    if (target.family === "Atari" && /^TRAP\s+0$/i.test(text)) return;
    if (target.family === "Atari" && keywords.has("TRAP")) {
      const trap = text.match(/^TRAP\b\s*(.*)$/i);
      if (trap) {
        checkDestination(entry, trap[1], "TRAP");
        return;
      }
    }
    // ON expression GOTO/GOSUB accepts a list of destinations.
    if (/^ON\b/i.test(text)) {
      const onJump = text.match(new RegExp(`\\b(${controls.join("|")})\\b\\s*(.*)$`, "i"));
      if (onJump) {
        for (const operand of onJump[2].split(",")) {
          checkDestination(entry, operand, onJump[1].toUpperCase().replace(/\s+/g, " "));
        }
      }
      return;
    }
    // In dialects where THEN itself transfers to a line, a bare literal is
    // a destination. Explicit GOTO/GOSUB in the THEN branch uses the normal path.
    if (/^IF\b/i.test(text) && keywords.has("THEN")) {
      const then = text.match(/\bTHEN\b\s*(.*)$/i);
      if (!then) return;
      const branch = then[1].trim();
      const explicit = branch.match(controlPattern);
      if (explicit) {
        const command = explicit[0].match(/^(GOTO|GO\s+TO|GOSUB|GO\s+SUB)\b/i)?.[1]
          .toUpperCase().replace(/\s+/g, " ") || "jump";
        checkDestination(entry, explicit[1], command);
      } else if (/^(?:\d+|@[A-Z][A-Z0-9]*)$/i.test(branch)) {
        checkDestination(entry, branch, "THEN");
      }
    }
  };

  for (const { entry, code } of codeLines) {
    const scanned = statements(code, ["MSX", "Amstrad"].includes(target.family)).statements;
    for (const { code: statement, data } of scanned) {
      if (!data) scan(entry, statement);
    }
  }
  return warnings;
}

export function analyzeSyntax(text, target, { labels = false } = {}) {
  const result = activeSourceLines(text, target);
  const issues = [...result.issues];
  const warnings = jumpDestinationWarnings(result.active, labels, target);
  const words = new Set((target.keywords || []).map(word => word.trim().toUpperCase()));
  const vocabulary = [...words].filter(word => /^[A-Z]/.test(word)).sort((a, b) => b.length - a.length);
  const supportsAssembler = ["BBCMODELA", "BBCMICRO", "BBCMASTER", "ELECTRON", "ACORNATOM"].includes(target.id);
  const apostropheComments = ["MSX", "Amstrad"].includes(target.family);
  let assembler = false;
  let previousNumber = -1;
  const add = (entry, message) => {
    if (issues.length < 100 && !issues.some(issue => issue.sourceLine === entry.line && issue.message === message)) {
      issues.push({ sourceLine: entry.line, message });
    }
  };
  for (const entry of result.active) {
    let code = entry.text.trim();
    if (supportsAssembler && (assembler || code.replace(/^\d+\s*/, "").startsWith("["))) {
      assembler = !code.includes("]");
      continue; // Assembler syntax is deliberately left to the converter/interpreter.
    }
    if (labels) {
      if (/^\d/.test(code)) add(entry, "Numbered lines are not used in label mode.");
      code = code.replace(/^@[A-Za-z][A-Za-z0-9]*:\s*/, "");
      if (!code) continue;
    } else {
      const number = code.match(/^(\d+)\s*/);
      if (!number) {
        add(entry, "This BASIC line needs a line number.");
        continue;
      }
      if (Number(number[1]) <= previousNumber) add(entry, "Line numbers must increase without duplicates in the active code.");
      previousNumber = Number(number[1]);
      code = code.slice(number[0].length);
    }
    const scanned = statements(code, apostropheComments);
    if (scanned.unclosedString) add(entry, "Possible unclosed quoted string.");
    for (const { code: raw, data } of scanned.statements) {
      const statement = raw.trim().toUpperCase();
      if (!statement || data) continue;
      if (supportsAssembler && statement.startsWith("*")) continue; // OS command.
      if (target.family === "Amstrad" && statement.startsWith("|")) continue; // RSX extension.
      let depth = 0;
      let unmatchedClose = false;
      for (const char of statement) {
        if (char === "(") depth++;
        if (char === ")" && --depth < 0) { unmatchedClose = true; break; }
      }
      if (depth || unmatchedClose) add(entry, "Parentheses are not balanced in this statement.");
      if (/[=+\-*/^<>]$/.test(statement)) add(entry, "An expression appears to be missing after the final operator.");
      const checkStatement = value => {
        if (!value || /^\d+$/.test(value) || /^@[A-Z][A-Z0-9]*$/.test(value)) return;
        if (value.startsWith("?")) return;
        // BASIC dialects use implicit assignment, including arrays and BBC indirection.
        if (/^(?:[A-Z][A-Z0-9_$%!#]*\s*(?:\([^)]*\))?|[?!$][A-Z0-9]+)\s*=/.test(value)) return;
        if (supportsAssembler && /^(?:PROC|FN)[A-Z_]/.test(value)) return;
        if (/^[A-Z]+\./.test(value)) return; // Native keyword abbreviations.
        const keyword = vocabulary.find(word => value.startsWith(word)
          && (!/[A-Z_$]/.test(value[word.length] || "")
            || ["PRINT", "LET", "FOR", "NEXT", "GOTO", "GOSUB", "IF", "DEF", "DIM", "READ"].includes(word)));
        if (!keyword) {
          const name = value.match(/^[A-Z][A-Z0-9_$]*/)?.[0] || value.slice(0, 16);
          add(entry, `Unrecognized statement “${name}” for ${target.name || target.id}; check its spelling or machine support.`);
        }
      };
      checkStatement(statement);
      if (/^LET(?:\s|$)/.test(statement) && !/=/.test(statement)) add(entry, "LET needs a variable, =, and a value.");
      if (/^IF(?:\s|$)/.test(statement)) {
        if (!supportsAssembler && !/\b(?:THEN|GOTO|GO TO)\b/.test(statement)) add(entry, "IF appears to be missing THEN or GOTO.");
        const then = statement.match(/\bTHEN\s*(.*)$/);
        if (then?.[1]) checkStatement(then[1]);
      }
      if (/^FOR(?:\s|$)/.test(statement)
          && (!/=/.test(statement) || !/(?:\b|\d)TO(?:\b|\d)/.test(statement))) {
        add(entry, "FOR needs a variable assignment and a TO limit.");
      }
      if (/^(?:LET|GOTO|GO TO|GOSUB|GO SUB|POKE|DIM|READ|INPUT)\s*$/.test(statement)) {
        add(entry, "This statement is missing its required argument.");
      }
    }
  }
  return { ...result, issues, warnings };
}

export function converterIssueSourceLine(message, analysis) {
  const physical = message.match(/Unknown or malformed directive at source line\s+(\d+)/i)
    || message.match(/\bLine\s+(\d+)\s+exceeds the 4096-byte line limit/i);
  if (physical) return Number(physical[1]);
  const explicit = message.match(/\bsource line\s+(\d+)/i);
  if (explicit) return analysis.active[Number(explicit[1]) - 1]?.line || Number(explicit[1]);
  const missingNumber = message.match(/\bBASIC line\s+(\d+)\s+must start with a line number/i);
  if (missingNumber) return analysis.active[Number(missingNumber[1]) - 1]?.line || null;
  const basicLine = message.match(/\bBASIC line(?: number)?\s+(\d+)/i);
  if (basicLine) {
    return analysis.active.find(entry => Number(entry.text.match(/^\s*(\d+)/)?.[1]) === Number(basicLine[1]))?.line || null;
  }
  const preprocessor = message.match(/\bLine:\s*(\d+)/);
  if (preprocessor) return analysis.logical[Number(preprocessor[1])]?.line || null;
  const direct = message.match(/\(line\s+(\d+)\)/i);
  if (direct) return analysis.logical[Number(direct[1]) - 1]?.line || null;
  const compiler = message.match(/\bLine\s+(\d+)\s+doesn.t start with a line number/i)
    || message.match(/\bline:\s*(\d+)/i) || message.match(/\bLine\s+No\.\s*(\d+)/i);
  return compiler ? analysis.active[Number(compiler[1]) - 1]?.line || null : null;
}
