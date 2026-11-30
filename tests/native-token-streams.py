"""Independent native-format fixtures for the bundled converters.

Atari string length and token/line structure references:
https://www.atarimagazines.com/analog/issue25/basictutorial.php
https://www.atarimax.com/jindroush.atari.org/afmtbas.html
MSX token and ASCII identifier format:
https://www.msx.org/wiki/Internal_Structure_Of_BASIC_listing
Oric DATA/REM state transitions: Atmos ROM disassembly $C5FA-$C670:
https://raxiss.com/article/id/29-Oric-Rom

Expected bytes and readers here do not call the converter's encoders, token
tables, or cassette builders. These are format tests, not firmware Run tests.
"""
import base64
import io
import json
from pathlib import Path
import struct
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
checks = 0


def check(ok, message):
    global checks
    assert ok, message
    checks += 1


def word(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def pair(build):
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(build["data"]))) as archive:
        check(archive.testzip() is None, "Paired output ZIP is invalid")
        return {name.rsplit(".", 1)[1]: archive.read(name) for name in archive.namelist()}


def atari_program(data):
    """Locate the token area using the saved BAS table pointers."""
    header = struct.unpack_from("<7H", data)
    _, vnt, vnte, vvt, stmtab, stmcur, starp = header
    check(vnt <= vnte < vvt <= stmtab <= stmcur < starp, "Atari BAS pointers are unordered")
    offset = lambda address: 14 + address - vnt
    check(offset(starp) == len(data), "Atari BAS end pointer does not match EOF")
    program = data[offset(stmtab):offset(stmcur)]
    immediate = data[offset(stmcur):offset(starp)]
    check(immediate == bytes.fromhex("00800a0a190f02433a16"),
          "Atari immediate SAVE line must contain a length-prefixed C: string")
    return program


def read_atari_lines(program):
    """Read statement offsets and decode SCONST/NCONST without engine helpers."""
    cursor = 0
    decoded = []
    while cursor < len(program):
        line = word(program, cursor)
        size = program[cursor + 2]
        record = program[cursor:cursor + size]
        check(len(record) == size and size >= 6, "Atari line length is invalid")
        statement = 3
        while statement < size:
            next_offset = record[statement]
            check(statement + 2 < next_offset <= size, "Atari statement offset is invalid")
            pos = statement + 2  # command byte follows the offset
            strings = []
            numbers = []
            while pos < next_offset - 1:
                token = record[pos]
                pos += 1
                if token == 0x0F:
                    length = record[pos]
                    pos += 1
                    check(pos + length <= next_offset - 1, "Atari SCONST overran statement")
                    strings.append(record[pos:pos + length].decode("ascii"))
                    pos += length
                elif token == 0x0E:
                    check(pos + 6 <= next_offset - 1, "Atari NCONST overran statement")
                    bcd = record[pos:pos + 6]
                    check(all((byte >> 4) < 10 and (byte & 15) < 10 for byte in bcd[1:]),
                          "Atari NCONST contains invalid BCD")
                    digits = "".join(f"{byte:02x}" for byte in bcd[1:])
                    numbers.append(int(digits) * 100 ** ((bcd[0] & 127) - 64 - 4))
                    pos += 6
            check(pos == next_offset - 1, "Atari operand boundary is invalid")
            check(record[pos] == (0x16 if next_offset == size else 0x14),
                  "Atari statement terminator is invalid")
            decoded.append((line, strings, numbers))
            statement = next_offset
        cursor += size
    check(cursor == len(program), "Atari line records did not reach EOF")
    return decoded


def atari_cassette_payload(cassette):
    cursor = 0
    recovered = b""
    saw_eof = False
    check(cassette[:4] == b"FUJI", "Atari CAS header missing")
    while cursor < len(cassette):
        kind = cassette[cursor:cursor + 4]
        length = word(cassette, cursor + 4)
        data = cassette[cursor + 8:cursor + 8 + length]
        check(len(data) == length, "Atari CAS chunk truncated")
        if kind == b"data":
            check(len(data) == 132 and data[:2] == b"\x55\x55", "Atari SIO record invalid")
            checksum = sum(data[:131])
            while checksum > 255:
                checksum = (checksum & 255) + (checksum >> 8)
            check(checksum == data[131], "Atari SIO checksum invalid")
            if data[2] == 0xFC:
                recovered += data[3:131]
            elif data[2] == 0xFA:
                recovered += data[3:3 + data[130]]
            elif data[2] == 0xFE:
                saw_eof = True
            else:
                raise AssertionError("Unknown Atari SIO record type")
        cursor += 8 + length
    check(cursor == len(cassette) and saw_eof, "Atari CAS has no EOF record")
    return recovered


def linked_lines(data, base, file_prefix=0):
    """Independently follow MSX/Oric line pointers; return raw statement bytes."""
    offset = file_prefix
    result = {}
    while word(data, offset):
        next_address = word(data, offset)
        next_offset = file_prefix + next_address - base
        check(offset + 5 <= next_offset <= len(data) - 2, "Broken linked BASIC line")
        check(data[next_offset - 1] == 0, "BASIC line lacks its null terminator")
        result[word(data, offset + 2)] = data[offset + 4:next_offset - 1]
        offset = next_offset
    check(offset + 2 == len(data), "BASIC line chain does not reach EOF")
    return result


atari_ids = ["ATARIBASICA", "ATARIBASICB", "ATARIBASICC", "ATARI400", "ATARI800",
             "ATARI600XL", "ATARI800XLB", "ATARI800XLC", "ATARI65XE", "ATARI130XE",
             "ATARI800XE", "ATARIXEGS"]
atari_cases = [
    ('10 PRINT "HELLO"\n', bytes.fromhex("0a000d0d200f0548454c4c4f16")),
    ('10 PRINT "";"A:B";"DATA PRINT"\n',
     bytes.fromhex("0a001b1b200f00150f03413a42150f0a44415441205052494e5416")),
    ("10 A1=10\n20 PRINT A1\n30 GOTO 10\n",
     bytes.fromhex("0a000f0f36802d0e40100000000016"
                   "14000707208016"
                   "1e000d0d0a0e40100000000016")),
]
msx_cases = [
    ("10 LET A1=1\n20 PRINT A1\n", {10: b"\x88 A1\xef\x12", 20: b"\x91 A1"}),
    ("10 LET a1b2%=12\n20 PRINT A1B2%+2\n30 DIM B2(3)\n40 LET B2(1)=A1B2%\n",
     {10: b"\x88 A1B2%\xef\x0f\x0c", 20: b"\x91 A1B2%\xf1\x13",
      30: b"\x86 B2(\x14)", 40: b"\x88 B2(\x12)\xefA1B2%"}),
    ('10 LET A1$="B2:3"\n20 PRINT A1$\n30 DATA A1,PRINT,"B2:3"\n',
     {10: b'\x88 A1$\xef"B2:3"', 20: b'\x91 A1$', 30: b'\x84 A1,PRINT,"B2:3"'}),
]
oric_cases = [
    ('10 DATA PRINT,GOTO,"A:PRINT",REM:PRINT "READY":REM PRINT:DATA ELSE\n',
     {10: b'\x91 PRINT,GOTO,"A:PRINT",REM:\xba "READY":\x9d PRINT:DATA ELSE'}),
    ('10 DATA "A"":PRINT",PRINT:PRINT "DONE"\n20 DATA STORE,RECALL,123,IF\n',
     {10: b'\x91 "A"":PRINT",PRINT:\xba "DONE"', 20: b'\x91 STORE,RECALL,123,IF'}),
]
requests = []
expected = []
for target in atari_ids:
    for source, fixture in atari_cases:
        requests.append(dict(machine=target, format="atari", source=source, filename="fixture.bas"))
        expected.append(("atari", fixture))
for target in ["MSX1", "MSX2"]:
    for source, fixture in msx_cases:
        requests.append(dict(machine=target, format="msx", source=source, filename="fixture.bas"))
        expected.append(("msx", fixture))
for target in ["ORIC1", "ATMOS"]:
    for source, fixture in oric_cases:
        requests.append(dict(machine=target, format="raw", source=source, filename="fixture.bas"))
        expected.append(("oric", fixture))
php = r'''
require "batoco-editor/server/conversion.php";
$requests = json_decode(stream_get_contents(STDIN), true, 512, JSON_THROW_ON_ERROR);
$results = [];
foreach ($requests as $request) $results[] = editorConvert($request);
echo json_encode($results, JSON_THROW_ON_ERROR);
'''
builds = json.loads(subprocess.check_output(
    ["php", "-r", php], input=json.dumps(requests).encode(), cwd=ROOT))
for build, (kind, fixture), request in zip(builds, expected, requests, strict=True):
    label = request["machine"] + ": " + request["source"].splitlines()[0]
    if kind == "atari":
        files = pair(build)
        program = atari_program(files["bas"])
        check(program == fixture, label + " differs from documented native Atari bytes: " + program.hex())
        decoded = read_atari_lines(program)
        if "HELLO" in request["source"]:
            check(decoded == [(10, ["HELLO"], [])], label + " failed independent SCONST decoding")
        if "GOTO" in request["source"]:
            check(decoded[-1] == (30, [], [10]), label + " line reference is not native BCD")
        check(atari_cassette_payload(files["cas"]) == files["bas"], label + " CAS lost BAS bytes")
    elif kind == "msx":
        files = pair(build)
        check(files["bas"][0] == 255, label + " missing MSX file marker")
        check(linked_lines(files["bas"], 0x8001, 1) == fixture, label + " corrupted identifier/token bytes")
        check(files["cas"][32:-7] == files["bas"][1:], label + " CAS changed MSX program bytes")
    else:
        check(linked_lines(base64.b64decode(build["data"]), 0x0501) == fixture,
              label + " did not preserve DATA/REM literally")

print(f"Passed {checks} independent token, line-pointer and cassette payload checks.")
