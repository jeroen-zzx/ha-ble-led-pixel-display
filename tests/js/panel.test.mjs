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
const {
  moveItem, screensForService, screenToWidget, widgetToScreen, conditionExpr, positionKeys,
} = globalThis.__bleLedPixelPanel;

test("moving stays inside the list", () => {
  assert.deepEqual(moveItem([1, 2, 3], 0, -1), [1, 2, 3]);
  assert.deepEqual(moveItem([1, 2, 3], 0, 1), [2, 1, 3]);
  assert.deepEqual(moveItem([1, 2, 3], 2, 1), [1, 2, 3]);
});

test("stored screens go back with their text and widget", () => {
  const stored = [
    { name: "a", action: "text", data: { value: "hi" }, duration: 10 },
    { name: "b", action: "send_layout", data: { text: "x" }, duration: 5, show_if: "{{ true }}", widget: { type: "text" } },
  ];
  assert.deepEqual(screensForService(stored), [
    { name: "a", action: "text", duration: 10, text: "hi" },
    { name: "b", action: "send_layout", duration: 5, data: { text: "x" }, show_if: "{{ true }}", widget: { type: "text" } },
  ]);
});

test("conditions become jinja", () => {
  assert.equal(conditionExpr({ entity: "sensor.price", op: ">", value: "0.35" }), "states('sensor.price') | float(0) > 0.35");
  assert.equal(conditionExpr({ entity: "binary_sensor.home", op: "on" }), "is_state('binary_sensor.home', 'on')");
  assert.equal(conditionExpr({ entity: "", op: ">" }), "");
  assert.equal(conditionExpr(null), "");
});

test("an energy widget shows the value with icon, only when the price is high", () => {
  const s = widgetToScreen({
    type: "energy", name: "Stroom", entity: "sensor.power", icon: "mdi:flash", unit: "W", duration: "8",
    color: "#ff0000", cond: { entity: "sensor.price", op: ">", value: "0.4" },
  }, [64, 16]);
  assert.equal(s.action, "send_layout");
  assert.equal(s.duration, 8);
  assert.equal(s.data.icon, "mdi:flash");
  assert.deepEqual(s.data.text_color, [255, 0, 0]);
  assert.match(s.data.text, /states\('sensor\.power'\)/);
  assert.match(s.data.text, / W$/);
  assert.equal(s.show_if, "{{ states('sensor.price') | float(0) > 0.4 }}");
  assert.equal(s.widget.entity, "sensor.power");
});

test("weather and calendar widgets", () => {
  const w = widgetToScreen({ type: "weather", entity: "weather.home" }, [64, 32]);
  assert.match(w.data.icon, /weather-partly-cloudy/);
  assert.equal(w.data.icon_y, 8);
  const c = widgetToScreen({ type: "calendar", entity: "calendar.family", cond: { entity: "input_boolean.x", op: "on" } }, [64, 16]);
  assert.equal(c.data.text_scroll, true);
  assert.equal(c.show_if, "{{ (state_attr('calendar.family', 'message') is not none) and (is_state('input_boolean.x', 'on')) }}");
});

test("widgets without what they need are refused", () => {
  assert.throws(() => widgetToScreen({ type: "sensor" }, [64, 16]), /need_entity/);
  assert.throws(() => widgetToScreen({ type: "advanced", action: "send_layout", data: "{nope" }, [64, 16]), /bad_json/);
});

test("advanced widgets and old screens round-trip", () => {
  const t = widgetToScreen({ type: "advanced", name: "hi", action: "text", text: "{{ now() }}" }, [64, 16]);
  assert.equal(t.text, "{{ now() }}");
  assert.equal(t.data, undefined);
  const old = { name: "i", action: "send_mdi_icon", data: { icon: "mdi:home" }, duration: 10 };
  const back = widgetToScreen(screenToWidget(old), [64, 16]);
  assert.equal(back.action, "send_mdi_icon");
  assert.deepEqual(back.data, { icon: "mdi:home" });
});

test("positions follow the layout", () => {
  assert.deepEqual(positionKeys("span_vertical", 2), ["pos_top", "pos_bottom"]);
  assert.deepEqual(positionKeys("span_horizontal", 3), ["pos_left", "pos_n", "pos_right"]);
  assert.deepEqual(positionKeys("span_grid", 4), ["pos_tl", "pos_tr", "pos_bl", "pos_br"]);
});

// The schedule (kept in step with schedule.py and tests/test_schedule.py).
test("a schedule block past midnight belongs to the day it starts", () => {
  const { schSpans } = globalThis.__bleLedPixelPanel;
  assert.deepEqual(schSpans({ days: [6], start: "22:00", end: "02:00" }), [[6 * 1440 + 1320, 7 * 1440], [0, 120]]);
  assert.deepEqual(schSpans({ days: [0], start: "08:00", end: "08:00" }), [[480, 480 + 1440]]);
});

test("nothing may overlap do not disturb; one layer not itself", () => {
  const { schClash } = globalThis.__bleLedPixelPanel;
  const night = { id: "n", layer: "dnd", days: [0, 1, 2, 3, 4, 5, 6], start: "19:00", end: "06:00" };
  const animals = { id: "a", layer: "animals", days: [0], start: "08:00", end: "12:00" };
  assert.equal(schClash([night], { layer: "carousel", days: [0], start: "18:00", end: "20:00" }, null), "sch_dnd_clash");
  assert.equal(schClash([animals], { layer: "dnd", days: [0], start: "11:00", end: "13:00" }, null), "sch_dnd_over");
  assert.equal(schClash([animals], { layer: "animals", days: [0], start: "11:00", end: "13:00" }, null), "sch_same_clash");
  assert.equal(schClash([animals], { layer: "animals", days: [0], start: "11:00", end: "13:00" }, "a"), null);
  assert.equal(schClash([night, animals], { layer: "brightness", days: [0], start: "07:00", end: "12:00" }, null), null);
  assert.equal(schClash([], { layer: "carousel", days: [], start: "07:00", end: "12:00" }, null), "sch_need_day");
});

test("the outcome: wake light first, then do not disturb, then on or off", () => {
  const { schOutcome, schWakeSpans } = globalThis.__bleLedPixelPanel;
  const blocks = [
    { layer: "dnd", days: [0, 1, 2, 3, 4, 5, 6], start: "19:00", end: "06:00" },
    { layer: "carousel", days: [0], start: "15:00", end: "19:00" },
  ];
  const wake = schWakeSpans({ enabled: true, days: [0], on_time: "05:30", off_time: "07:00",
    ramp_enabled: true, ramp_start: "06:30", ramp_minutes: 60 });
  assert.deepEqual(wake, [[330, 450]]); // 05:30 until the ramp ends at 07:30
  assert.deepEqual(schOutcome(blocks, wake, 0), [
    [0, 330, "dnd"], [330, 450, "wake"], [450, 900, "off"], [900, 1140, "on"], [1140, 1440, "dnd"],
  ]);
});
