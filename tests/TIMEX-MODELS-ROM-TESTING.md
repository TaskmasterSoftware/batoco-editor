# Other Timex models and Microdigital clones

Local tests use the creator's explicitly permitted uploads, read unchanged into
memory. No firmware is added to Git, the browser bundle or the editor ZIP.

| Target | Image size | Hardware/profile | Result |
| --- | ---: | --- | --- |
| TC2048 | 16,384 bytes | ZX84 TC2048 / SCLD | TAP, TZX, WAV and raw Run load through the ROM; BASIC calculates and displays 42 |
| TS1500 | 8,192 bytes | ZX84 TS1500, built-in 16 KiB RAM | Native P and generated WAV cassette load; BASIC calculates and displays 42 |
| TK85 | 10,240 bytes | Related TS1500 scaffold only | Standard BASIC calculation passes, but the core truncates the extra 2 KiB ROM; Run disabled |
| TK90X | 16,384 bytes | Related 48K Spectrum scaffold only | Standard BASIC calculation passes; exact timing/ULA and extensions unverified; Run disabled |
| TK95 | 16,384 bytes | Related 48K Spectrum scaffold only | Separately supplied image passes calculation; exact timing/ULA and extensions unverified; Run disabled |

The supplied TK90 and TK95 images have identical bytes. That does not prove the
models are interchangeable: targets, roles and future model verification stay
separate. TK models are made by Microdigital, not Timex.

## Running the checks

```
python tests/timex-models-run.py /path/tc2048.rom /path/ts1500.rom /path/tk85.rom /path/tk90.rom /path/tk95.rom
```

The test uses a disposable ROM-free application copy, blocks external browser
requests, converts real BASIC with the bundled engine, loads each image, and
checks variables plus calculated display output. The editor path uploads and
reuses TC2048/TS1500 roles, starts their Run frames, checks rendered output
against the verified core framebuffer, and closes them. WAV/raw Run remains
disabled only for the unverified TK clones. A passing related-core diagnostic
is not a completed machine implementation.

Separate synthetic tests cover role sizes, 10 KiB TK85 save/read, exact folder
isolation, generated containers, and keeping ROM bytes out of the ZIP.

## Sources and limits

- [Timex Computer World: TC2048](https://loadzx.com/timexcomputerworld/tc2048/)
  distinguishes its Spectrum-compatible 16 KiB ROM and SCLD screen modes from
  the 2068's HOME/EXROM and AY hardware.
- [Timex Sinclair: TS1500](https://www.timexsinclair.com/computers/timex-sinclair-1500/index.html)
  describes built-in 16 KiB RAM, revised ROM and hardware differences.
- [Clube do TK90X: Microdigital](http://www.tk90x.com.br/Microdigital.html)
  identifies TK85 as a 10 KiB-ROM TS1500-compatible clone and TK90X/TK95 as
  Spectrum clones.
- [Unoeste technology museum: TK85](http://sites.unoeste.br/museu/tk-85)
  documents its 10 KiB ROM, two cassette speeds and peripherals.

Only standard compatible BASIC subsets are currently tokenized for TK targets.
Microdigital-specific commands/characters, TK85 extension ROM behavior, precise
clone timing, peripherals and general game compatibility are not certified.
TC2048 screen-mode fidelity and TS1500 peripheral/expansion accuracy are not
established by these BASIC tests. Sound for the new targets is not enabled.
