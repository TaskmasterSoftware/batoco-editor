import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { analyzeSyntax, activeSourceLines, converterIssueSourceLine } from "../batoco-editor/assets/syntax-rules.js";
import { createLanguage } from "../batoco-editor/assets/language.js";

const { machines } = JSON.parse(execFileSync("php", ["-r",
  "require 'batoco-editor/server/catalog.php'; echo json_encode(editorCatalog());"
], { encoding: "utf8" }));
let checks = 0;
function check(value, message) { assert(value, message); checks++; }
const target = id => machines.find(machine => machine.id === id);
const issues = (text, id = "SPECTRUM", options) => analyzeSyntax(text, target(id), options).issues;
const warnings = (text, id = "SPECTRUM", options) => analyzeSyntax(text, target(id), options).warnings;
for (const machine of machines) {
  check(analyzeSyntax(machine.sample, machine).issues.length === 0, `False warning in ${machine.id} sample`);
}
for (const id of ["TC2048", "TS1500", "TK85", "TK90", "TK95"]) {
  check(issues(`#!machine:${id}\nLET A=6*7\nPRINT A\n#!end-machine:\n#!machine:C64\nNOT VALID BASIC\n#!end-machine:\n`,
    id, { labels: true }).length === 0, `${id} checked an inactive block or rejected unnumbered BASIC`);
  check(issues("10 LET A=\n", id).length > 0, `${id} failed to highlight an incomplete expression`);
}
check(issues('10 LET A=\n20 PRINT (2+3\n30 IF A PRINT A\n').length === 3, "Common errors were not collected across the program");
check(issues('10 BEEP 1,2\n', "C64").length === 1, "Spectrum BEEP accepted as a C64 statement");
check(issues('10 BEEP 1,2\n').length === 0, "Spectrum BEEP incorrectly warned");
check(issues('10 PRINT "(":REM unmatched ) and "\n20 DATA )abc,foo(:PRINT 2\n').length === 0, "Strings, REM or DATA were checked as expressions");
check(warnings('10 GOTO 999\n20 PRINT "GOSUB 888"\n25 GOTO "555"\n30 REM GOTO 777\n40 DATA GOSUB 666\n50 GOTO A+1\n60 GOSUB 10\n').length === 1,
  "Jump checking did not distinguish missing literals from strings, comments, DATA, computed targets, and valid lines");
check(warnings("10 GO TO 30\n20 GO SUB 999\n30 PRINT 1\n", "SPECTRUM").some(issue => /GO SUB destination 999/.test(issue.message)),
  "Spectrum GO TO/GO SUB dialect fixture was not checked");
check(warnings("10 IF A THEN 30\n20 IF B THEN 999\n30 PRINT 1\n", "SPECTRUM").some(issue => /THEN destination 999/.test(issue.message)),
  "Spectrum implicit THEN destination fixture was not checked");
check(warnings("10 ON X GOTO 20,999\n20 PRINT 1\n", "ATARIBASICA").some(issue => /GOTO destination 999/.test(issue.message)),
  "Atari ON GOTO destination list was not checked");
check(warnings("10 ON X GOSUB 20,999\n20 PRINT 1\n", "ATARIBASICA").some(issue => /GOSUB destination 999/.test(issue.message)),
  "Atari ON GOSUB destination list was not checked");
check(warnings("10 TRAP 999\n20 TRAP 0\n30 PRINT 1\n", "ATARIBASICA").length === 1
  && /TRAP destination 999/.test(warnings("10 TRAP 999\n", "ATARIBASICA")[0].message),
  "Atari TRAP destination was not checked or trap reset zero was treated as missing");
check(warnings("10 ON ERROR GOTO 0\n20 PRINT 1\n", "CPC464").length === 0,
  "CPC error-trap line zero was treated as a missing destination");
check(warnings("10 GOTO 999\n20 GOSUB 888\n", "ZX81").length === 2,
  "ZX81 GO TO/GO SUB fixture was not checked");
const labelWarnings = analyzeSyntax("@START:\nGOTO @END\nGOSUB @MISSING\n@END:\nPRINT 1\n", target("SPECTRUM"), { labels: true }).warnings;
check(labelWarnings.length === 1 && /@MISSING/.test(labelWarnings[0].message), "Label-mode destinations were not resolved against active labels");
const conditionalJump = '#!machine:C64\n10 GOTO 999\n#!end-machine:\n'
  + '#!machine:SPECTRUM\n10 GOTO 20\n20 PRINT 1\n#!end-machine:\n';
check(warnings(conditionalJump, "SPECTRUM").length === 0, "Excluded jump target produced a warning");
check(warnings(conditionalJump, "C64").length === 1, "Active machine block did not warn for missing jump destination");
const conditionalAtariTrap = '#!machine:ATARIBASICA\n10 TRAP 999\n#!end-machine:\n'
  + '#!machine:SPECTRUM\n10 PRINT 1\n#!end-machine:\n';
check(warnings(conditionalAtariTrap, "ATARIBASICA").length === 1
  && warnings(conditionalAtariTrap, "SPECTRUM").length === 0,
  "Atari TRAP warning ignored its active machine block");
check(warnings('#!machine:C64\n@FOREIGN:\n#!end-machine:\n@START:\nGOTO @FOREIGN\n',
  "SPECTRUM", { labels: true }).length === 1,
  "Label definitions from an excluded machine block were accepted");
check(issues("10 ' unmatched ( comment\n20 PRINT 1 ' ) comment\n", "CPC6128").length === 0, "Native apostrophe comments were parsed");
check(issues("10 PRINT '1\n", "BBCMICRO").length === 0, "BBC PRINT newline was treated as a comment");
check(issues('10 LET A=1\n10 PRINT A\n').length === 1, "Duplicate line numbers not flagged");
const wrapped = '#!machine:C64, VIC20\n10 BEEP 1,2\n#!end-machine:\n#!machine:SPECTRUM\n10 PRINT 1\n#!end-machine:\n';
check(issues(wrapped).length === 0, "Excluded group produced warnings");
check(issues(wrapped, "C64")[0]?.sourceLine === 2, "Included group did not map to physical source");
check(issues('#!machine-not:SPECTRUM\nBROKEN\n#!end-machine:\n10 PRINT 1\n').length === 0, "machine-not exclusion ignored");
check(issues('#!machine-sub-type:SPECTRUM\n10 LET A=\n#!end-machine:\n', "PLUS3").length === 1, "Subtype matching does not use converter subtype");
check(issues('#!machine-not-sub-type:SPECTRUM\nBROKEN\n#!end-machine:\n10 PRINT 1\n', "TIMEX").length === 0, "Negative subtype exclusion ignored");
check(issues('#!machine:C64\nBROKEN\n#!end-machine:\n@LOOP:\nPRINT 1\nGOTO @LOOP\n', "SPECTRUM", { labels: true }).length === 0, "Label mode is not respected");
check(issues('10 PRINT \\\n(1+2)\n').length === 0, "Continuation was treated as two statements");
check(issues('#!machine:C64\n10 PRINT 1\n').some(issue => /end-machine/.test(issue.message)), "Unclosed machine block not flagged");
check(issues('#!end-machine:\n10 PRINT 1\n').length === 1, "Unmatched block ending not flagged");
check(issues("10 *FX 4,1\n20 DEF PROCtest\n30 ENDPROC\n", "BBCMICRO").length === 0, "BBC OS command or PROC syntax incorrectly warned");
check(issues("10 |DISC\n20 PRINT 1\n", "CPC464").length === 0, "RSX command incorrectly warned");
check(issues('10 [\n20 LDA #0\n30 STA &70\n40 ]\n', "BBCMICRO").length === 0, "Assembler was parsed as BASIC");
const future = { id: "FUTURE", subMachine: "FUTURE", name: "Future BASIC", keywords: ["NEWCOMMAND"], family: "Future" };
check(analyzeSyntax("10 NEWCOMMAND\n", future).issues.length === 0, "New catalog vocabulary requires a hardcoded machine branch");
const mapped = activeSourceLines('# comment\n#!machine:C64\n10 PRINT 1\n#!end-machine:\n20 PRINT 2\n', target("C64"));
check(converterIssueSourceLine("Line 2 doesn't start with a line number: test", mapped) === 5, "C64 converter line not mapped");
check(converterIssueSourceLine("Unclosed string on BASIC line 10", mapped) === 3, "BASIC number not mapped to source line");
check(converterIssueSourceLine("Unknown or malformed directive at source line 2.", mapped) === 2, "Physical directive diagnostic not mapped");
const mixedBlocks = '#!machine:C64\n10 PRINT 1\n#!end-machine:\n'
  + '#!machine-not:C64\n20 PRINT 2\n#!end-machine:\n'
  + '#!machine-sub-type:SPECTRUM\n30 PRINT 3\n#!end-machine:\n'
  + '#!machine-not-sub-type:SPECTRUM\n40 PRINT 4\n#!end-machine:\n';
const spectrumBlocks = activeSourceLines(mixedBlocks, target("SPECTRUM"));
check(spectrumBlocks.inactiveLines.join(",") === "2,11", "Positive/negative machine and subtype exclusions were not mapped to physical lines");
const c64Blocks = activeSourceLines(mixedBlocks, target("C64"));
check(c64Blocks.inactiveLines.join(",") === "5,8", "Changing target did not update excluded machine and subtype lines");
const spectrumHighlight = createLanguage(target("SPECTRUM")).highlight(mixedBlocks);
check((spectrumHighlight.match(/class="inactive-machine-line"/g) || []).length === 2,
  "Inactive BASIC lines were not wrapped for subdued highlighting");
check(!spectrumHighlight.includes('inactive-machine-line"><span class="token-directive"'),
  "Machine directives were dimmed with their excluded contents");
console.log(`Passed ${checks} advisory syntax and source-mapping checks.`);
