// SPDX-License-Identifier: GPL-3.0-or-later
// See ../../../third-party/jsbeeb/COPYING and INTEGRATION.md.
import { prepareBbcModelB } from "../../bbc-loader.js";

const canvas = document.querySelector("canvas");
const context = canvas.getContext("2d");
let machine, channel, timer, received = false;
const send = (type, extra = {}) => parent.postMessage({ type, channel, ...extra }, location.origin);
function stop() {
  clearInterval(timer);
  machine?.exit();
}
function fail(error) {
  stop();
  send("batoco-machine-error", { message: error.message });
}
window.addEventListener("message", async event => {
  if (received || event.source !== parent || event.origin !== location.origin ||
      event.data?.type !== "batoco-machine-start" || typeof event.data.channel !== "string") return;
  received = true;
  channel = event.data.channel;
  try {
    if (event.data.format !== "bbc") throw new Error("The BBC runner requires native BBC BASIC.");
    machine = await prepareBbcModelB({
      ...event.data,
      paint(pixels) {
        context.putImageData(new ImageData(new Uint8ClampedArray(pixels.buffer), 1024, 625), 0, 0);
      }
    });
    let announced = false;
    timer = setInterval(() => {
      try {
        machine.tick();
        if (!announced && machine.started) {
          announced = true;
          send("batoco-machine-started");
        }
      } catch (error) { fail(error); }
    }, 20);
    canvas.focus();
  } catch (error) { fail(error); }
});
canvas.addEventListener("keydown", event => {
  if (!machine || event.ctrlKey || event.metaKey || event.altKey) return;
  event.preventDefault();
  machine.cpu.sysvia.keyDown(event.keyCode, event.shiftKey);
});
canvas.addEventListener("keyup", event => {
  event.preventDefault();
  machine?.cpu.sysvia.keyUp(event.keyCode);
});
canvas.addEventListener("blur", () => machine?.cpu.sysvia.clearKeys());
canvas.addEventListener("click", () => canvas.focus());
window.addEventListener("pagehide", stop);
