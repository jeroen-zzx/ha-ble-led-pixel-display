// The pixel editor's grid, run without a browser: node --test tests/js
import test from "node:test";
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import path from "node:path";

globalThis.HTMLElement = class {};
globalThis.customElements = { define() {}, get() { return undefined; } };
globalThis.window = globalThis;
globalThis.document = { createElement() { return {}; } };

const file = path.resolve("custom_components/ble_led_pixel/www/ble-led-pixel-editor-card.js");
await import(pathToFileURL(file).href);
const { PixelGrid, hexToRgb, rgbToHex } = globalThis.__bleLedPixelEditorCard;

test("colours convert both ways", () => {
  assert.deepEqual(hexToRgb("#ff8000"), [255, 128, 0]);
  assert.equal(rgbToHex([255, 128, 0]), "#ff8000");
});

test("set ignores pixels outside the grid", () => {
  const grid = new PixelGrid(4, 2);
  assert.equal(grid.set(4, 0, [1, 2, 3]), false);
  assert.equal(grid.set(-1, 0, [1, 2, 3]), false);
  assert.equal(grid.set(3, 1, [1, 2, 3]), true);
  assert.deepEqual(grid.get(3, 1), [1, 2, 3]);
});

test("fill stops at other colours", () => {
  const grid = new PixelGrid(5, 1);
  grid.set(2, 0, [255, 255, 255]);
  grid.fill(0, 0, [255, 0, 0]);
  assert.deepEqual(grid.get(1, 0), [255, 0, 0]);
  assert.deepEqual(grid.get(2, 0), [255, 255, 255]);
  assert.deepEqual(grid.get(3, 0), [0, 0, 0]);
});

test("rgba round trip puts transparency on black", () => {
  const grid = new PixelGrid(2, 1);
  grid.fromRgba(new Uint8ClampedArray([255, 0, 0, 255, 255, 255, 255, 0]));
  assert.deepEqual(grid.get(0, 0), [255, 0, 0]);
  assert.deepEqual(grid.get(1, 0), [0, 0, 0]);
  assert.deepEqual(Array.from(grid.toRgba()), [255, 0, 0, 255, 0, 0, 0, 255]);
});

test("undo snapshots restore", () => {
  const grid = new PixelGrid(2, 2);
  const before = grid.snapshot();
  grid.set(0, 0, [9, 9, 9]);
  grid.restore(before);
  assert.deepEqual(grid.get(0, 0), [0, 0, 0]);
});
