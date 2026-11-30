# c64js integration

Source: https://github.com/mborgbrant/c64js
Pinned revision: d456c275eb0544113206c81d73581972c1cf40b8
Author: Mikael Borgbrant, 2015–2016. Software licence: MIT (LICENSE.MD).

Only the CPU, VIC, CIA, RAM, ROM interface, memory mapping, I/O and keyboard
source files are included, unmodified. Original source locations are src/js/
(cpu-6510.js is from src/js/cpu/). The upstream README and MIT notice are retained.
The original main loop, menu, demo, fonts, games, ROM dump JavaScript, ROM
binaries and third-party SID/audio libraries are deliberately excluded.

Batoco's separate iframe runner supplies user-selected BASIC (8192 bytes),
KERNAL (8192 bytes), and character (4096 bytes) ROMs, loads a BASIC PRG into
RAM after boot, updates BASIC pointers, and queues RUN. No original machine
ROM is supplied or downloaded automatically.

This is an early, incomplete C64 emulator. Batoco currently advertises only
C64 BASIC PRG execution, not D64/disk-drive emulation or full game compatibility.
SID audio is not implemented in this integration; writes are ignored and this
limitation is shown in the runner. Upstream SID dependencies are not bundled.
