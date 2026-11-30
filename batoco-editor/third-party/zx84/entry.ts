/**
 * ROM-free core preparation for the next Run phases. These cores are NOT
 * advertised as Run adapters until their exact machine/container pair has
 * passed a firmware-backed loading and execution test. Enabled adapters and
 * prepared-only models are listed separately in server/emulator-coverage.php.
 */
import { Vic20Machine } from "@/machines/vic20/vic20-machine.ts";
import { Plus4Machine } from "@/machines/plus4/plus4-machine.ts";
import { C128Machine } from "@/machines/c128/c128-machine.ts";
import { Zx8xMachine } from "@/machines/zx8x/zx8x-machine.ts";
import { Spectrum } from "@/machines/spectrum/spectrum.ts";
import { CpcMachine } from "@/machines/cpc/cpc-machine.ts";
export { LambdaMachine } from "@/machines/lambda/lambda-machine.ts";
export { AudioMixer } from "@/machines/shared/audio-mixer.ts";
export { createBlankDisk, DISK_FORMATS, serializeDSK } from "@/media/floppy/dsk.ts";

const factories = {
  VIC20: () => new Vic20Machine("vic20"),
  PLUS4: () => new Plus4Machine("plus4"),
  C128: () => new C128Machine(),
  ZX80: () => new Zx8xMachine("zx80"),
  ZX81: () => new Zx8xMachine("zx81"),
  TC2048: () => new Spectrum("tc2048"),
  TS1500: () => new Zx8xMachine("ts1500"),
  // The three Microdigital targets are scaffolds only until their own ROM and
  // hardware behavior are verified. TK85 shares the TS1500's ZX81-family base;
  // TK90/TK95 currently use the 48K Spectrum-compatible base.
  TK85: () => new Zx8xMachine("ts1500"),
  TK90: () => new Spectrum("zx48k"),
  TK95: () => new Spectrum("zx48k"),
  PLUS3: () => new Spectrum("zx128kplus3"),
  TIMEX: (locale: "uk" | "us" = "uk") => new Spectrum("ts2068", null, locale),
  CPC464: () => new CpcMachine("cpc464"),
  CPC664: () => new CpcMachine("cpc664"),
  CPC6128: () => new CpcMachine("cpc6128"),
};

export function createPendingRunCore(id: keyof typeof factories, locale: "uk" | "us" = "uk") {
  if (!Object.hasOwn(factories, id)) {
    throw new Error(`No exact prepared core exists for ${String(id)}.`);
  }
  return id === "TIMEX" ? factories.TIMEX(locale) : factories[id]();
}

export const validationStatus = "firmware-backed Run verification required";
