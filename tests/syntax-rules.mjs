import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { analyzeSyntax, activeSourceLines, converterIssueSourceLine } from "../batoco-editor/assets/syntax-rules.js";

const { machines } = JSON.parse(execFileSync("php", ["-r",
  "require 'batoco-editor/server/catalog.php'; echo json_encode(editorCatalog());"
], { encoding: "utf8" }));
let checks = 0;
function check(value, message) { assert(value, message); checks++; }
const target = id => machines.find(machine => machine.id === id);
const issues = (text, id = "SPECTRUM", options) => analyzeSyntax(text, target(id), options).issues;
for (const machine of machines) {
  check(analyzeSyntax(machine.sample, machine).issues.length === 0, `False warning in ${machine.id} sample`);
}
check(issues('10 LET A=\n20 PRINT (2+3\n30 IF A PRINT A\n').length === 3, "Common errors were not collected across the program");
check(issues('10 BEEP 1,2\n', "C64").length === 1, "Spectrum BEEP accepted as a C64 statement");
check(issues('10 BEEP 1,2\n').length === 0, "Spectrum BEEP incorrectly warned");
check(issues('10 PRINT "(":REM unmatched ) and "\n20 DATA )abc,foo(:PRINT 2\n').length === 0, "Strings, REM or DATA were checked as expressions");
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
console.log(`Passed ${checks} advisory syntax and source-mapping checks.`);
