// The LED Panels page's pure helpers, run without a browser: node --test tests/js
import test from "node:test";
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import path from "node:path";

globalThis.HTMLElement = class {};
globalThis.customElements = { define() {}, get() { return undefined; } };
globalThis.window = globalThis;

const file = path.resolve("custom_components/ble_led_pixel/www/ble-led-pixel-panel.js");
await import(pathToFileURL(file).href);
const { moveItem, screenFromForm, screensForService } = globalThis.__bleLedPixelPanel;

test("moving stays inside the list", () => {
  assert.deepEqual(moveItem([1, 2, 3], 0, -1), [1, 2, 3]);
  assert.deepEqual(moveItem([1, 2, 3], 0, 1), [2, 1, 3]);
  assert.deepEqual(moveItem([1, 2, 3], 2, 1), [1, 2, 3]);
});

test("form values become a screen", () => {
  assert.deepEqual(
    screenFromForm({ name: " clock ", action: "text", text: "{{ now() }}", duration: "15", show_if: "" }),
    { name: "clock", action: "text", text: "{{ now() }}", duration: 15 },
  );
  assert.deepEqual(
    screenFromForm({ name: "i", action: "send_mdi_icon", data: '{"icon": "mdi:home"}', duration: "" }),
    { name: "i", action: "send_mdi_icon", data: { icon: "mdi:home" } },
  );
  assert.throws(() => screenFromForm({ name: "", action: "text" }));
  assert.throws(() => screenFromForm({ name: "x", action: "send_layout", data: "{nope" }));
});

test("stored text screens go back with their text", () => {
  const stored = [{ name: "a", action: "text", data: { value: "hi" }, duration: 10 }];
  assert.deepEqual(screensForService(stored), [{ name: "a", action: "text", duration: 10, text: "hi" }]);
});
