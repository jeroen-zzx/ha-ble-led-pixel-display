/*
 * BLE LED Pixel Display: the "LED Panels" page in the sidebar.
 *
 * Added by the integration as soon as a panel or group is set up. Everything
 * in one place: every panel and group with its preview, power, brightness and
 * text; the pixel editor; the carousel of each display (add, edit, reorder and
 * remove screens without YAML); and notifications.
 *
 * Reads GET /api/ble_led_pixel/overview and changes things only through the
 * integration's entities and actions, so nothing here bypasses their checks.
 */

const PANEL_VERSION = "2.6.0";

const SCREEN_ACTIONS = [
  "text", "send_layout", "send_text", "send_mdi_icon", "show_drawing", "send_photo",
  "show_gallery_image", "send_image_file", "send_image_data", "show_emoji", "show_slot",
  "show_preset", "set_scoreboard", "set_countdown", "set_stopwatch", "send_test_pattern",
];

// What the data of a new screen starts as, per action: a working example.
const DATA_EXAMPLES = {
  send_layout: { icon: "mdi:thermometer", text: "{{ states('sensor.outside_temperature') }}°" },
  send_text: { text: "Hello", animation: 1, color: [0, 200, 255] },
  send_mdi_icon: { icon: "mdi:home" },
  show_drawing: { name: "heart" },
  send_photo: { media: "media-source://media_source/local/photo.jpg" },
  show_gallery_image: { motif: "heart" },
  send_image_file: { file_path: "/config/www/picture.png" },
  send_image_data: { data: "" },
  show_emoji: { emoji: "😀" },
  show_slot: { slot: 1 },
  show_preset: { preset: 1 },
  set_scoreboard: { home: 0, away: 0 },
  set_countdown: { running: true, minutes: 5 },
  set_stopwatch: { running: true },
  send_test_pattern: {},
};

const PANEL_TEXTS = {
  en: {
    title: "LED Panels", overview: "Overview", draw: "Draw", carousel: "Carousel",
    notifications: "Notifications", add_panel: "Add panel or group", refresh: "Refresh",
    panel: "Panel", group: "Group", mirror: "mirror", span_horizontal: "side by side",
    span_vertical: "stacked", span_grid: "2×2 grid", members: "Panels",
    power: "On", brightness: "Brightness", text: "Text", show: "Show",
    carousel_on: "Carousel", now: "Now", nothing: "—", not_loaded: "Not set up (yet)",
    display: "Display", screens: "Screens", no_screens: "No screens yet. Add one below.",
    new_screen: "New screen", edit_screen: "Edit screen", name: "Name", action: "Action",
    duration: "Seconds", show_if: "Show only if (template, optional)", data: "Data (JSON)",
    save: "Save", cancel: "Cancel", remove: "Delete", up: "Up", down: "Down", edit: "Edit",
    next: "Next screen", confirm_remove: "Delete this screen?", bad_json: "The data is not valid JSON",
    priority: "Priority", low: "low", normal: "normal", high: "high", critical: "critical",
    send: "Send", dismiss_all: "Dismiss all", queued: "waiting", sent: "Sent", failed: "Failed",
    no_displays: "No panels yet. Add one with the button above.",
    text_hint: "Templates work, e.g. {{ states('sensor.x') }}",
    settings: "Settings",
  },
  nl: {
    title: "LED-panelen", overview: "Overzicht", draw: "Tekenen", carousel: "Carrousel",
    notifications: "Meldingen", add_panel: "Paneel of groep toevoegen", refresh: "Vernieuwen",
    panel: "Paneel", group: "Groep", mirror: "gespiegeld", span_horizontal: "naast elkaar",
    span_vertical: "boven elkaar", span_grid: "2×2-raster", members: "Panelen",
    power: "Aan", brightness: "Helderheid", text: "Tekst", show: "Tonen",
    carousel_on: "Carrousel", now: "Nu", nothing: "—", not_loaded: "(Nog) niet ingesteld",
    display: "Scherm", screens: "Schermen", no_screens: "Nog geen schermen. Voeg er hieronder een toe.",
    new_screen: "Nieuw scherm", edit_screen: "Scherm aanpassen", name: "Naam", action: "Actie",
    duration: "Seconden", show_if: "Alleen tonen als (template, optioneel)", data: "Gegevens (JSON)",
    save: "Opslaan", cancel: "Annuleren", remove: "Verwijderen", up: "Omhoog", down: "Omlaag", edit: "Aanpassen",
    next: "Volgend scherm", confirm_remove: "Dit scherm verwijderen?", bad_json: "De gegevens zijn geen geldige JSON",
    priority: "Prioriteit", low: "laag", normal: "normaal", high: "hoog", critical: "kritiek",
    send: "Versturen", dismiss_all: "Alles wegklikken", queued: "wachtend", sent: "Verstuurd", failed: "Mislukt",
    no_displays: "Nog geen panelen. Voeg er een toe met de knop hierboven.",
    text_hint: "Templates werken, bijv. {{ states('sensor.x') }}",
    settings: "Instellingen",
  },
  de: {
    title: "LED-Panels", overview: "Übersicht", draw: "Zeichnen", carousel: "Karussell",
    notifications: "Meldungen", add_panel: "Panel oder Gruppe hinzufügen", refresh: "Aktualisieren",
    panel: "Panel", group: "Gruppe", mirror: "gespiegelt", span_horizontal: "nebeneinander",
    span_vertical: "übereinander", span_grid: "2×2-Raster", members: "Panels",
    power: "An", brightness: "Helligkeit", text: "Text", show: "Anzeigen",
    carousel_on: "Karussell", now: "Jetzt", nothing: "—", not_loaded: "(Noch) nicht eingerichtet",
    display: "Anzeige", screens: "Bildschirme", no_screens: "Noch keine Bildschirme. Unten einen hinzufügen.",
    new_screen: "Neuer Bildschirm", edit_screen: "Bildschirm bearbeiten", name: "Name", action: "Aktion",
    duration: "Sekunden", show_if: "Nur anzeigen wenn (Template, optional)", data: "Daten (JSON)",
    save: "Speichern", cancel: "Abbrechen", remove: "Löschen", up: "Hoch", down: "Runter", edit: "Bearbeiten",
    next: "Nächster Bildschirm", confirm_remove: "Diesen Bildschirm löschen?", bad_json: "Die Daten sind kein gültiges JSON",
    priority: "Priorität", low: "niedrig", normal: "normal", high: "hoch", critical: "kritisch",
    send: "Senden", dismiss_all: "Alle entfernen", queued: "wartend", sent: "Gesendet", failed: "Fehlgeschlagen",
    no_displays: "Noch keine Panels. Mit der Schaltfläche oben hinzufügen.",
    text_hint: "Templates funktionieren, z. B. {{ states('sensor.x') }}",
    settings: "Einstellungen",
  },
};

function pt(hass, key) {
  const lang = ((hass && hass.language) || "en").slice(0, 2);
  return (PANEL_TEXTS[lang] || PANEL_TEXTS.en)[key] || PANEL_TEXTS.en[key] || key;
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[c]);
}

/** Move one item of a list up (-1) or down (+1); pure, so it can be tested. */
function moveItem(list, index, delta) {
  const target = index + delta;
  if (target < 0 || target >= list.length) return list.slice();
  const copy = list.slice();
  [copy[index], copy[target]] = [copy[target], copy[index]];
  return copy;
}

/** A screen from the form's values, in the shape set_carousel takes. */
function screenFromForm({ name, action, text, data, duration, show_if }) {
  const screen = { name: String(name || "").trim(), action };
  if (!screen.name) throw new Error("name");
  if (action === "text") {
    screen.text = String(text || "");
  } else {
    screen.data = data && String(data).trim() ? JSON.parse(data) : {};
  }
  const seconds = parseFloat(duration);
  if (seconds > 0) screen.duration = seconds;
  if (show_if && String(show_if).trim()) screen.show_if = String(show_if).trim();
  return screen;
}

/** Stored screens as set_carousel wants them back (text screens keep their text). */
function screensForService(screens) {
  return screens.map((s) => {
    const out = { name: s.name, action: s.action, duration: s.duration };
    if (s.action === "text") out.text = (s.data || {}).value ?? s.text ?? "";
    else out.data = s.data || {};
    if (s.show_if) out.show_if = s.show_if;
    return out;
  });
}

class BleLedPixelPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview";
    this._selected = null;
    this._overview = null;
    this._editing = null; // index of the screen in the form, -1 for a new one
    this._status = "";
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._render();
      this._load();
    } else {
      this._updateLive();
    }
  }

  set narrow(value) {
    this._narrow = value;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.narrow = value;
  }

  set panel(value) {
    this._panel = value;
  }

  async _load() {
    try {
      this._overview = await this._hass.callApi("GET", "ble_led_pixel/overview");
    } catch (err) {
      this._overview = { displays: [], error: err.message || String(err) };
    }
    const ids = this._overview.displays.map((d) => d.entry_id);
    if (!ids.includes(this._selected)) this._selected = ids[0] || null;
    this._render();
  }

  _display() {
    return (this._overview?.displays || []).find((d) => d.entry_id === this._selected) || null;
  }

  _state(entityId) {
    return entityId ? this._hass.states[entityId] : undefined;
  }

  async _call(domain, service, data, target) {
    try {
      await this._hass.callService(domain, service, data, target);
      return true;
    } catch (err) {
      this._setStatus(`${pt(this._hass, "failed")}: ${err.message || err}`);
      return false;
    }
  }

  _setStatus(text) {
    this._status = text;
    const el = this.shadowRoot.querySelector(".status");
    if (el) el.textContent = text;
  }

  // --- rendering -------------------------------------------------------------

  _render() {
    const h = this._hass;
    if (!h) return;
    const tabs = ["overview", "draw", "carousel", "notifications"];
    const displays = this._overview?.displays || [];
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; background: var(--primary-background-color); min-height: 100vh;
          color: var(--primary-text-color); font-family: var(--paper-font-body1_-_font-family, sans-serif); }
        .toolbar { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 12px;
          background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
        .toolbar .title { font-size: 20px; flex: 1; }
        .toolbar a, .toolbar button.link { color: inherit; text-decoration: none; font: inherit; background: none;
          border: 1px solid currentColor; border-radius: 6px; padding: 4px 10px; cursor: pointer; }
        .tabs { display: flex; gap: 4px; padding: 8px 12px 0; flex-wrap: wrap; }
        .tabs button { font: inherit; border: none; background: none; padding: 8px 14px; cursor: pointer;
          color: var(--secondary-text-color); border-bottom: 2px solid transparent; }
        .tabs button.on { color: var(--primary-color); border-bottom-color: var(--primary-color); }
        .content { padding: 12px; max-width: 1200px; }
        .grid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); }
        ha-card, .card { display: block; padding: 12px; border-radius: 12px;
          background: var(--card-background-color, #fff); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.2)); }
        .card h2 { margin: 0 0 4px; font-size: 18px; display: flex; gap: 8px; align-items: center; }
        .badge { font-size: 12px; padding: 1px 8px; border-radius: 10px; background: var(--secondary-background-color); }
        .muted { color: var(--secondary-text-color); font-size: 13px; }
        .row { display: flex; gap: 8px; align-items: center; margin-top: 8px; flex-wrap: wrap; }
        .row label { min-width: 90px; }
        input[type=text], input[type=number], select, textarea { font: inherit; padding: 5px 8px; border-radius: 6px;
          border: 1px solid var(--divider-color, #ccc); background: var(--card-background-color, #fff); color: inherit; }
        input[type=text] { flex: 1; min-width: 120px; }
        textarea { width: 100%; min-height: 90px; font-family: monospace; box-sizing: border-box; }
        input[type=range] { flex: 1; }
        button.act { font: inherit; padding: 5px 12px; border-radius: 6px; cursor: pointer;
          border: 1px solid var(--divider-color, #ccc); background: var(--card-background-color, #fff); color: inherit; }
        button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border: none; }
        .preview { margin-top: 8px; }
        .picker { margin-bottom: 12px; }
        .tablewrap { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; }
        @media (max-width: 640px) { td.desc, th.desc { display: none; } .content { padding: 8px; } }
        td, th { text-align: left; padding: 6px 4px; border-bottom: 1px solid var(--divider-color, #ddd); vertical-align: top; }
        td.actions { white-space: nowrap; text-align: right; }
        td.actions button { padding: 2px 8px; }
        .status { min-height: 1.3em; margin-top: 8px; color: var(--secondary-text-color); }
        .form { margin-top: 12px; }
        .form .row > label { min-width: 160px; }
        .hint { font-size: 12px; color: var(--secondary-text-color); }
      </style>
      <div class="toolbar">
        <ha-menu-button></ha-menu-button>
        <div class="title">${esc(pt(h, "title"))}</div>
        <button class="link" data-act="refresh">${esc(pt(h, "refresh"))}</button>
        <a href="/config/integrations/integration/ble_led_pixel">${esc(pt(h, "add_panel"))}</a>
      </div>
      <div class="tabs">
        ${tabs.map((tab) => `<button data-tab="${tab}" class="${tab === this._tab ? "on" : ""}">${esc(pt(h, tab))}</button>`).join("")}
      </div>
      <div class="content">
        ${this._overview?.error ? `<div class="card">${esc(this._overview.error)}</div>` : ""}
        ${this._overview && !displays.length ? `<div class="card">${esc(pt(h, "no_displays"))}</div>` : ""}
        ${displays.length && this._tab !== "overview" ? this._pickerHtml(displays) : ""}
        <div class="body"></div>
        <div class="status">${esc(this._status)}</div>
      </div>`;

    const menu = this.shadowRoot.querySelector("ha-menu-button");
    menu.hass = h;
    menu.narrow = this._narrow;
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((b) =>
      b.addEventListener("click", () => {
        this._tab = b.dataset.tab;
        this._editing = null;
        this._render();
      }));
    this.shadowRoot.querySelector("[data-act=refresh]").addEventListener("click", () => this._load());
    const picker = this.shadowRoot.querySelector("select.display");
    if (picker) picker.addEventListener("change", () => {
      this._selected = picker.value;
      this._editing = null;
      this._render();
    });

    if (!displays.length) return;
    const body = this.shadowRoot.querySelector(".body");
    if (this._tab === "overview") this._renderOverview(body, displays);
    else if (this._tab === "draw") this._renderDraw(body);
    else if (this._tab === "carousel") this._renderCarousel(body);
    else this._renderNotifications(body);
  }

  _pickerHtml(displays) {
    const h = this._hass;
    return `<div class="picker row"><label>${esc(pt(h, "display"))}</label>
      <select class="display">
        ${displays.map((d) => `<option value="${esc(d.entry_id)}" ${d.entry_id === this._selected ? "selected" : ""}>
          ${esc(d.title)} (${esc(pt(h, d.kind))})</option>`).join("")}
      </select></div>`;
  }

  _modeLabel(d) {
    if (d.kind !== "group") return pt(this._hass, "panel");
    return `${pt(this._hass, "group")} · ${pt(this._hass, d.mode || "mirror")}`;
  }

  _renderOverview(body, displays) {
    const h = this._hass;
    const titles = Object.fromEntries(displays.map((d) => [d.entry_id, d.title]));
    body.innerHTML = `<div class="grid">${displays.map((d) => `
      <div class="card" data-entry="${esc(d.entry_id)}">
        <h2>${esc(d.title)} <span class="badge">${esc(this._modeLabel(d))}</span></h2>
        ${d.kind === "group" ? `<div class="muted">${esc(pt(h, "members"))}: ${d.members.map((m) => esc(titles[m] || m)).join(", ")}</div>` : ""}
        ${d.loaded ? "" : `<div class="muted">${esc(pt(h, "not_loaded"))}</div>`}
        <div class="preview"></div>
        <div class="row"><label>${esc(pt(h, "power"))}</label><input type="checkbox" class="power"></div>
        <div class="row"><label>${esc(pt(h, "brightness"))}</label><input type="range" class="brightness" min="1" max="100"><span class="bval"></span></div>
        <div class="row"><input type="text" class="text" placeholder="${esc(pt(h, "text"))}"><button class="act primary show">${esc(pt(h, "show"))}</button></div>
        <div class="row"><label>${esc(pt(h, "carousel_on"))}</label><input type="checkbox" class="carousel">
          <span class="muted">${esc(pt(h, "now"))}: <span class="screen"></span></span>
          <button class="act next">${esc(pt(h, "next"))}</button></div>
      </div>`).join("")}</div>`;

    for (const d of displays) {
      const card = body.querySelector(`[data-entry="${CSS.escape(d.entry_id)}"]`);
      const e = d.entities;
      if (e.preview) {
        const preview = card.querySelector(".preview");
        customElements.whenDefined("ble-led-pixel-card").then(() => {
          const el = document.createElement("ble-led-pixel-card");
          el.setConfig({ entity: e.preview, frame_width: 4 });
          el.hass = this._hass;
          preview.append(el);
        });
      }
      card.querySelector(".power").addEventListener("change", (ev) =>
        this._call("switch", ev.target.checked ? "turn_on" : "turn_off", {}, { entity_id: e.power }));
      const range = card.querySelector(".brightness");
      range.addEventListener("input", () => { card.querySelector(".bval").textContent = range.value; });
      range.addEventListener("change", () =>
        this._call("number", "set_value", { value: Number(range.value) }, { entity_id: e.brightness }));
      const text = card.querySelector(".text");
      const show = () => this._call("text", "set_value", { value: text.value }, { entity_id: e.display });
      card.querySelector(".show").addEventListener("click", show);
      text.addEventListener("keydown", (ev) => { if (ev.key === "Enter") show(); });
      card.querySelector(".carousel").addEventListener("change", (ev) =>
        this._call("switch", ev.target.checked ? "turn_on" : "turn_off", {}, { entity_id: e.carousel }));
      card.querySelector(".next").addEventListener("click", () =>
        this._call("button", "press", {}, { entity_id: e.carousel_next }));
      ["power", "brightness", "display", "carousel"].forEach((key) => {
        if (!e[key]) card.querySelectorAll(`.${key === "display" ? "text, .show" : key}`).forEach((el) => { el.disabled = true; });
      });
    }
    this._updateLive();
  }

  /** Bring switches, sliders and texts up to date without rebuilding the page. */
  _updateLive() {
    const root = this.shadowRoot;
    root.querySelectorAll("ble-led-pixel-card, ble-led-pixel-editor-card, ha-menu-button").forEach((el) => {
      el.hass = this._hass;
    });
    for (const d of this._overview?.displays || []) {
      const card = root.querySelector(`.grid [data-entry="${CSS.escape(d.entry_id)}"]`);
      if (!card) continue;
      const e = d.entities;
      const power = this._state(e.power);
      card.querySelector(".power").checked = power?.state === "on";
      const range = card.querySelector(".brightness");
      const bright = this._state(e.brightness);
      if (bright && root.activeElement !== range) {
        range.value = parseFloat(bright.state) || 50;
        card.querySelector(".bval").textContent = range.value;
      }
      const text = card.querySelector(".text");
      const display = this._state(e.display);
      if (display && this.shadowRoot.activeElement !== text && !text.dataset.touched) {
        text.value = display.state === "unknown" ? "" : display.state;
      }
      text.oninput = () => { text.dataset.touched = "1"; };
      card.querySelector(".carousel").checked = this._state(e.carousel)?.state === "on";
      const screen = this._state(e.carousel_screen);
      card.querySelector(".screen").textContent =
        screen && !["unknown", "unavailable"].includes(screen.state) ? screen.state : pt(this._hass, "nothing");
    }
  }

  _renderDraw(body) {
    const d = this._display();
    if (!d || !d.entities.display) return;
    customElements.whenDefined("ble-led-pixel-editor-card").then(() => {
      const el = document.createElement("ble-led-pixel-editor-card");
      el.setConfig({ entity: d.entities.display, title: d.title });
      el.hass = this._hass;
      body.append(el);
    });
  }

  _renderCarousel(body) {
    const h = this._hass;
    const d = this._display();
    if (!d) return;
    const c = d.carousel || { enabled: false, screens: [] };
    const screens = c.screens || [];
    const describe = (s) => s.action === "text" ? (s.data?.value ?? "") : JSON.stringify(s.data || {});
    body.innerHTML = `
      <div class="card">
        <div class="row">
          <label>${esc(pt(h, "carousel_on"))}</label><input type="checkbox" class="enabled" ${c.enabled ? "checked" : ""}>
          <button class="act next">${esc(pt(h, "next"))}</button>
        </div>
        <h3>${esc(pt(h, "screens"))}</h3>
        ${screens.length ? `<div class="tablewrap"><table>
          <tr><th>${esc(pt(h, "name"))}</th><th>${esc(pt(h, "action"))}</th><th class="desc"></th><th>${esc(pt(h, "duration"))}</th><th></th></tr>
          ${screens.map((s, i) => `<tr>
            <td>${esc(s.name)}${s.show_if ? ` <span class="badge">if</span>` : ""}</td>
            <td>${esc(s.action)}</td>
            <td class="muted desc">${esc(describe(s).slice(0, 80))}</td>
            <td>${esc(s.duration)}</td>
            <td class="actions">
              <button class="act" data-move="${i}" data-delta="-1" title="${esc(pt(h, "up"))}">↑</button>
              <button class="act" data-move="${i}" data-delta="1" title="${esc(pt(h, "down"))}">↓</button>
              <button class="act" data-edit="${i}">${esc(pt(h, "edit"))}</button>
              <button class="act" data-remove="${i}">${esc(pt(h, "remove"))}</button>
            </td></tr>`).join("")}
        </table></div>` : `<div class="muted">${esc(pt(h, "no_screens"))}</div>`}
        ${this._editing === null ? `<div class="row"><button class="act primary add">+ ${esc(pt(h, "new_screen"))}</button></div>` : this._formHtml(screens)}
      </div>`;

    body.querySelector(".enabled").addEventListener("change", async (ev) => {
      await this._call("switch", ev.target.checked ? "turn_on" : "turn_off", {}, { entity_id: d.entities.carousel });
      this._load();
    });
    body.querySelector(".next").addEventListener("click", () =>
      this._call("button", "press", {}, { entity_id: d.entities.carousel_next }));
    const add = body.querySelector(".add");
    if (add) add.addEventListener("click", () => { this._editing = -1; this._render(); });
    body.querySelectorAll("[data-move]").forEach((b) => b.addEventListener("click", () =>
      this._saveScreens(moveItem(screens, Number(b.dataset.move), Number(b.dataset.delta)))));
    body.querySelectorAll("[data-edit]").forEach((b) => b.addEventListener("click", () => {
      this._editing = Number(b.dataset.edit);
      this._render();
    }));
    body.querySelectorAll("[data-remove]").forEach((b) => b.addEventListener("click", () => {
      if (!confirm(pt(h, "confirm_remove"))) return;
      this._saveScreens(screens.filter((_, i) => i !== Number(b.dataset.remove)));
    }));
    if (this._editing !== null) this._wireForm(body, screens);
  }

  _formHtml(screens) {
    const h = this._hass;
    const s = this._editing >= 0 ? screens[this._editing] : { name: "", action: "text", data: {}, duration: 10 };
    const text = s.action === "text" ? (s.data?.value ?? "") : "";
    const data = s.action === "text" ? "" : JSON.stringify(s.data || {}, null, 2);
    return `<div class="form">
      <h3>${esc(pt(h, this._editing >= 0 ? "edit_screen" : "new_screen"))}</h3>
      <div class="row"><label>${esc(pt(h, "name"))}</label><input type="text" class="f-name" value="${esc(s.name)}"></div>
      <div class="row"><label>${esc(pt(h, "action"))}</label><select class="f-action">
        ${SCREEN_ACTIONS.map((a) => `<option value="${a}" ${a === s.action ? "selected" : ""}>${a}</option>`).join("")}
      </select></div>
      <div class="row f-text-row"><label>${esc(pt(h, "text"))}</label><input type="text" class="f-text" value="${esc(text)}"></div>
      <div class="f-data-row"><label>${esc(pt(h, "data"))}</label><textarea class="f-data">${esc(data)}</textarea></div>
      <div class="hint">${esc(pt(h, "text_hint"))}</div>
      <div class="row"><label>${esc(pt(h, "duration"))}</label><input type="number" class="f-duration" min="2" max="3600" value="${esc(s.duration ?? 10)}"></div>
      <div class="row"><label>${esc(pt(h, "show_if"))}</label><input type="text" class="f-show-if" value="${esc(s.show_if || "")}"></div>
      <div class="row"><button class="act primary f-save">${esc(pt(h, "save"))}</button>
        <button class="act f-cancel">${esc(pt(h, "cancel"))}</button></div>
    </div>`;
  }

  _wireForm(body, screens) {
    const q = (sel) => body.querySelector(sel);
    const sync = () => {
      const isText = q(".f-action").value === "text";
      q(".f-text-row").style.display = isText ? "" : "none";
      q(".f-data-row").style.display = isText ? "none" : "";
    };
    q(".f-action").addEventListener("change", () => {
      const example = DATA_EXAMPLES[q(".f-action").value];
      if (example && !q(".f-data").value.trim()) q(".f-data").value = JSON.stringify(example, null, 2);
      sync();
    });
    sync();
    q(".f-cancel").addEventListener("click", () => { this._editing = null; this._render(); });
    q(".f-save").addEventListener("click", () => {
      let screen;
      try {
        screen = screenFromForm({
          name: q(".f-name").value, action: q(".f-action").value, text: q(".f-text").value,
          data: q(".f-data").value, duration: q(".f-duration").value, show_if: q(".f-show-if").value,
        });
      } catch (err) {
        this._setStatus(err.message === "name" ? pt(this._hass, "name") : pt(this._hass, "bad_json"));
        return;
      }
      const list = screensForService(screens);
      if (this._editing >= 0) list[this._editing] = screen;
      else list.push(screen);
      this._editing = null;
      this._saveScreens(list, true);
    });
  }

  async _saveScreens(screens, alreadyConverted = false) {
    const d = this._display();
    const payload = alreadyConverted ? screens : screensForService(screens);
    if (await this._call("ble_led_pixel", "set_carousel", { screens: payload }, { entity_id: d.entities.display })) {
      this._setStatus(pt(this._hass, "sent"));
    }
    await this._load();
  }

  _renderNotifications(body) {
    const h = this._hass;
    const d = this._display();
    if (!d) return;
    body.innerHTML = `<div class="card">
      <div class="row"><input type="text" class="n-text" placeholder="${esc(pt(h, "text"))}"></div>
      <div class="row"><label>${esc(pt(h, "priority"))}</label><select class="n-priority">
        ${["low", "normal", "high", "critical"].map((p) => `<option value="${p}" ${p === "normal" ? "selected" : ""}>${esc(pt(h, p))}</option>`).join("")}
      </select>
      <label>${esc(pt(h, "duration"))}</label><input type="number" class="n-duration" min="2" max="3600" value="8"></div>
      <div class="row"><button class="act primary n-send">${esc(pt(h, "send"))}</button>
        <button class="act n-dismiss">${esc(pt(h, "dismiss_all"))}</button>
        <span class="muted">${esc(pt(h, "queued"))}: ${esc(d.carousel?.queued ?? 0)}</span></div>
      <div class="hint">${esc(pt(h, "text_hint"))}</div>
    </div>`;
    body.querySelector(".n-send").addEventListener("click", async () => {
      const ok = await this._call("ble_led_pixel", "show_notification", {
        name: "panel", text: body.querySelector(".n-text").value,
        priority: body.querySelector(".n-priority").value,
        duration: Number(body.querySelector(".n-duration").value) || 8,
      }, { entity_id: d.entities.display });
      if (ok) this._setStatus(pt(h, "sent"));
    });
    body.querySelector(".n-dismiss").addEventListener("click", () =>
      this._call("ble_led_pixel", "dismiss_notification", {}, { entity_id: d.entities.display }));
  }
}

if (!customElements.get("ble-led-pixel-panel")) {
  customElements.define("ble-led-pixel-panel", BleLedPixelPanel);
}

globalThis.__bleLedPixelPanel = { moveItem, screenFromForm, screensForService, PANEL_VERSION };
