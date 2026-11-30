/** Local PHP-backed ROM picker. ROM bytes are never put in browser storage. */
export function createRomPicker() {
  const dialog = document.querySelector("#romDialog");
  const select = document.querySelector("#savedRomSelect");
  const input = document.querySelector("#romInput");
  const archiveInput = document.querySelector("#romArchiveInput");
  const useButton = document.querySelector("#romUseButton");
  const uploadButton = document.querySelector("#romUploadButton");
  const archiveButton = document.querySelector("#romArchiveButton");
  const library = document.querySelector("#savedRomLibrary");
  const libraryStatus = document.querySelector("#romLibraryStatus");
  const status = document.querySelector("#romStatus");
  let csrfToken = "";
  let pending = null;
  let choice = null;
  let generation = 0;
  let isBusy = false;
  let profile = { role: "spectrum48", title: "Spectrum 48K ROM", bytes: 16384 };

  function machineFolder(role) {
    if (role.startsWith("bbcb")) return "bbc-model-b";
    if (role.startsWith("bbcmaster")) return "bbc-master-128";
    if (role.startsWith("cpc464")) return "cpc464";
    if (role.startsWith("cpc664")) return "cpc664";
    if (role.startsWith("cpc6128")) return "cpc6128";
    if (role.startsWith("plus3")) return "spectrum-plus3";
    if (role === "spectrum48") return "spectrum48";
    for (const prefix of ["c64", "vic20", "plus4", "c128", "zx80", "zx81", "timex2068", "tc2048", "ts1500", "tk85", "tk90", "tk95", "lambda1", "lambda2", "nf300", "electron"]) {
      if (role.startsWith(prefix)) return prefix;
    }
    throw new Error(`No ROM folder is configured for ${role}.`);
  }

  function busy(value) {
    isBusy = value;
    select.disabled = value || !select.options.length;
    useButton.disabled = value || !select.options.length;
    uploadButton.disabled = value;
    archiveButton.disabled = value;
    for (const button of library.querySelectorAll("button")) button.disabled = value;
  }

  async function request(url, options = {}) {
    const response = await fetch(url, {
      credentials: "same-origin", cache: "no-store",
      ...options
    });
    let payload;
    try {
      payload = await response.json();
    } catch {
      throw new Error("The local server could not read or save the ROM. Check PHP upload settings and folder permissions.");
    }
    if (!response.ok || payload?.ok !== true) {
      throw new Error(payload?.error || "The local ROM request failed.");
    }
    return payload;
  }

  function finish(rom, current) {
    if (!dialog.open || generation !== current) return;
    const raw = atob(rom.data);
    if (raw.length !== profile.bytes) throw new Error(`The saved ROM must contain exactly ${profile.bytes / 1024} KiB.`);
    choice = { filename: rom.filename, bytes: Uint8Array.from(raw, char => char.charCodeAt(0)) };
    dialog.close();
  }

  function renderLibrary(roms, current) {
    if (!dialog.open || generation !== current) return;
    library.replaceChildren();
    if (!roms.length) {
      libraryStatus.textContent = "No saved images found in the machine folders.";
      return;
    }
    libraryStatus.textContent = "";
    for (const rom of roms) {
      const item = document.createElement("li");
      item.className = "rom-library-item";
      const details = document.createElement("span");
      details.className = "rom-library-details";
      details.textContent = `${rom.machine} / ${rom.role} · ${rom.filename} · ${rom.bytes} bytes`;
      if (rom.bytes !== rom.expectedBytes) {
        details.textContent += ` (expected ${rom.expectedBytes} bytes)`;
      }
      const remove = document.createElement("button");
      remove.className = "rom-library-remove";
      remove.type = "button";
      remove.textContent = "Remove";
      remove.disabled = isBusy;
      remove.setAttribute("aria-label", `Remove ${rom.machine} ${rom.role} ROM ${rom.filename}`);
      remove.addEventListener("click", () => removeSavedRom(rom, current));
      item.append(details, remove);
      library.append(item);
    }
  }

  async function refreshLibrary(current) {
    library.replaceChildren();
    libraryStatus.textContent = "Loading saved images…";
    const payload = await request("api.php?action=roms&manage=1");
    renderLibrary(payload.roms, current);
  }

  async function refreshSelection(current) {
    const payload = await request(`api.php?${new URLSearchParams({ action: "roms", role: profile.role })}`);
    if (!dialog.open || generation !== current) return;
    const matching = payload.roms.filter(rom => rom.bytes === profile.bytes);
    select.replaceChildren();
    for (const rom of matching) {
      const option = document.createElement("option");
      option.value = rom.file || rom.filename;
      option.textContent = rom.file || rom.filename;
      select.append(option);
    }
    if (matching.length) select.selectedIndex = 0;
  }

  async function removeSavedRom(rom, current) {
    if (!dialog.open || generation !== current) return;
    if (!window.confirm(`Permanently remove ${rom.machine} / ${rom.role} — ${rom.filename}? Only this image will be deleted.`)) return;
    busy(true);
    status.textContent = `Removing ${rom.machine} / ${rom.role}…`;
    try {
      const query = new URLSearchParams({ action: "roms", file: rom.file, role: rom.role });
      await request(`api.php?${query}`, {
        method: "DELETE", headers: { "X-CSRF-Token": csrfToken }
      });
      if (!dialog.open || generation !== current) return;
      for (const option of [...select.options]) {
        if (option.value === rom.file) option.remove();
      }
      status.textContent = `Removed ${rom.machine} / ${rom.role} — ${rom.filename}.`;
      await refreshLibrary(current);
    } catch (error) {
      if (generation === current) {
        libraryStatus.textContent = error.message;
        status.textContent = error.message;
      }
    } finally {
      if (generation === current) busy(false);
    }
  }

  dialog.addEventListener("close", () => {
    generation++;
    const resolve = pending;
    pending = null;
    resolve?.(choice);
    choice = null;
  });
  document.querySelector("#romClose").addEventListener("click", () => dialog.close());
  uploadButton.addEventListener("click", () => input.click());
  archiveButton.addEventListener("click", () => archiveInput.click());

  useButton.addEventListener("click", async () => {
    if (!select.value) return;
    const current = generation;
    busy(true);
    status.textContent = "Reading saved ROM…";
    try {
      const payload = await request(`api.php?${new URLSearchParams({ action: "roms", file: select.value, role: profile.role })}`);
      finish(payload.rom, current);
    } catch (error) {
      if (generation === current) status.textContent = error.message;
    } finally {
      if (generation === current) busy(false);
    }
  });

  input.addEventListener("change", async () => {
    const file = input.files?.[0];
    input.value = "";
    if (!file) return;
    const combinedTimex = profile.role === "timex2068home" && file.size === 24576;
    if ((!combinedTimex && file.size !== profile.bytes) || !/\.(?:rom|bin)$/i.test(file.name)) {
      status.textContent = `Choose a ${profile.bytes / 1024} KiB ${profile.title} .rom or .bin file. The ROM must be obtained separately.`;
      return;
    }
    const current = generation;
    busy(true);
    status.textContent = combinedTimex
      ? "Splitting the combined TS2068 ROM into its HOME and EXROM roles…"
      : "Saving ROM in the local roms folder…";
    let savedHome = null;
    try {
      const saveRole = async (role, bytes, filename) => {
        const body = new FormData();
        body.append("rom", bytes, filename);
        body.append("role", role);
        return request("api.php?action=roms", {
          method: "POST", headers: { "X-CSRF-Token": csrfToken }, body
        });
      };
      let payload;
      if (combinedTimex) {
        const stem = file.name.replace(/\.(?:rom|bin)$/i, "") || "ts2068";
        const homeBytes = file.slice(0, 16384, "application/octet-stream");
        const exromBytes = file.slice(16384, 24576, "application/octet-stream");
        payload = await saveRole("timex2068home", homeBytes, `${stem}-home.rom`);
        savedHome = payload.rom;
        if (!savedHome || savedHome.bytes !== 16384 || typeof savedHome.filename !== "string") {
          throw new Error("The server did not confirm the saved 16 KiB HOME ROM.");
        }
        if (!dialog.open || generation !== current) return;
        try {
          const exromPayload = await saveRole("timex2068exrom", exromBytes, `${stem}-exrom.rom`);
          const savedExrom = exromPayload.rom;
          if (!savedExrom || savedExrom.bytes !== 8192 || typeof savedExrom.filename !== "string") {
            throw new Error("The server did not confirm the saved 8 KiB EXROM.");
          }
        } catch (error) {
          throw new Error(`The HOME ROM was saved, but EXROM could not be saved: ${error.message} Upload the same combined image again to retry.`);
        }
      } else {
        payload = await saveRole(profile.role, file, file.name);
      }
      if (!dialog.open || generation !== current) return;
      const saved = combinedTimex ? savedHome : payload.rom;
      if (!saved || saved.bytes !== profile.bytes || typeof saved.filename !== "string") {
        throw new Error("The server response did not confirm a saved ROM. Check the machine folder and try again.");
      }
      const option = document.createElement("option");
      option.value = saved.filename;
      option.textContent = saved.filename;
      select.replaceChildren(option);
      select.value = saved.filename;
      status.textContent = combinedTimex
        ? "Combined TS2068 image saved as HOME and EXROM in roms/timex2068/. Click “Use selected ROM” to continue."
        : `Upload complete. Saved to roms/${profile.machineFolder}/. Click “Use selected ROM” to continue.`;
      try {
        await refreshLibrary(current);
      } catch (error) {
        libraryStatus.textContent = error.message;
      }
    } catch (error) {
      if (generation === current) status.textContent = error.message;
    } finally {
      if (generation === current) busy(false);
    }
  });

  archiveInput.addEventListener("change", async () => {
    const file = archiveInput.files?.[0];
    archiveInput.value = "";
    if (!file) return;
    if (!/\.zip$/i.test(file.name)) {
      status.textContent = "Choose a .zip archive containing files named machine/role.rom, such as c64/basic.rom.";
      return;
    }
    if (file.size > 1048576) {
      status.textContent = "The ZIP archive must be no larger than 1 MiB.";
      return;
    }
    const current = generation;
    busy(true);
    status.textContent = "Checking the ZIP set before saving firmware…";
    try {
      const body = new FormData();
      body.append("archive", file, file.name);
      const payload = await request("api.php?action=roms", {
        method: "POST", headers: { "X-CSRF-Token": csrfToken }, body
      });
      if (!dialog.open || generation !== current) return;
      const result = payload.import;
      if (!result || !Array.isArray(result.files) || !Number.isInteger(result.imported)) {
        throw new Error("The server did not confirm the imported firmware set.");
      }
      const added = result.imported - result.alreadyPresent;
      status.textContent = `ZIP checked: saved ${added} firmware image${added === 1 ? "" : "s"}; ${result.alreadyPresent} already existed and were left unchanged.`;
      try {
        await refreshSelection(current);
      } catch (error) {
        status.textContent += ` The set was saved, but the selected role list could not refresh: ${error.message}`;
      }
      try {
        await refreshLibrary(current);
      } catch (error) {
        libraryStatus.textContent = error.message;
      }
    } catch (error) {
      if (generation === current) status.textContent = error.message;
    } finally {
      if (generation === current) busy(false);
    }
  });

  return {
    async choose(token, requestedProfile = null) {
      if (pending) return null;
      const requested = requestedProfile || { role: "spectrum48", title: "Spectrum 48K ROM", bytes: 16384 };
      profile = { ...requested, machineFolder: machineFolder(requested.role) };
      document.querySelector("#romDialogTitle").textContent = profile.title;
      const step = profile.firmwareStep && profile.firmwareTotal
        ? ` This is ROM ${profile.firmwareStep} of ${profile.firmwareTotal}.`
        : "";
      const uploadHelp = profile.role === "timex2068home"
        ? "upload a 16 KiB HOME image or a combined 24 KiB TS2068 image (which is split into HOME and EXROM)"
        : `upload a ${profile.bytes / 1024} KiB .rom or .bin file`;
      document.querySelector("#romPickerDescription").textContent = `Choose a matching file already in roms/${profile.machineFolder}/, or ${uploadHelp} you have permission to use. No machine ROM is supplied.${step}`;
      document.querySelector("#savedRomLabel").textContent = `Saved ${profile.title} files (${profile.bytes / 1024} KiB)`;
      csrfToken = token;
      choice = null;
      const current = ++generation;
      select.replaceChildren();
      library.replaceChildren();
      busy(true);
      status.textContent = "Looking for saved ROMs…";
      libraryStatus.textContent = "Loading saved images…";
      const result = new Promise(resolve => { pending = resolve; });
      dialog.showModal();
      try {
        const payload = await request(`api.php?${new URLSearchParams({ action: "roms", role: profile.role })}`);
        if (generation === current && dialog.open) {
          // The role-aware API filters by machine, role, size and safe legacy names.
          const matching = payload.roms.filter(rom => rom.bytes === profile.bytes);
          for (const rom of matching) {
            const option = document.createElement("option");
            option.value = rom.file || rom.filename;
            option.textContent = rom.file || rom.filename;
            select.append(option);
          }
          status.textContent = matching.length
            ? "Choose a saved ROM or upload another one."
            : `No saved ${profile.bytes / 1024} KiB ROMs yet. Upload your ${profile.title} to save it for later.`;
          await refreshLibrary(current);
        }
      } catch (error) {
        if (generation === current) status.textContent = error.message;
      } finally {
        if (generation === current) busy(false);
      }
      return result;
    }
  };
}
