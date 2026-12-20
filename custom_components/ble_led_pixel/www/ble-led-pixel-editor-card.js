/*
 * BLE LED Pixel Editor card
 *
 * Draw on a panel (or a panel group) pixel by pixel, or start from a photo
 * that the integration turns into pixel art, then send it. Drawings can be
 * saved under a name; automations show them with the show_drawing action.
 *
 * It talks to the integration only through Home Assistant's own API:
 *   POST /api/ble_led_pixel/pixelart   photo -> pixel art preview
 *   GET/POST/DELETE /api/ble_led_pixel/drawings
 *   action ble_led_pixel.send_image_data on the Display entity
 *
 * Served by the integration itself; nothing to install separately.
 */

const EDITOR_CARD_TYPE = "ble-led-pixel-editor-card";
const EDITOR_VERSION = "2.6.0";

const SWATCHES = [
  "#000000", "#ffffff", "#808080", "#ff0000", "#ff6000", "#ffc800",
  "#ffff00", "#80ff00", "#00ff00", "#00ffa0", "#00ffff", "#0080ff",
  "#0000ff", "#8000ff", "#ff00ff", "#ff0080",
];

const EDITOR_TEXTS = {
  en: {
    pen: "Pen", eraser: "Eraser", fill: "Fill", picker: "Pick colour",
    undo: "Undo", clear: "Clear", send: "Send to panel", sent: "Sent",
    photo: "Start from a photo", converting: "Converting…",
    crop: "Crop", smart: "Smart", center: "Centre", fit: "Whole photo", manual: "Choose the part",
    recenter: "Centre", zoom: "Zoom", frame_hint: "Drag the frame to the part you want.",
    colors: "Colours", palette: "Palette", adaptive: "From the photo",
    vivid: "Vivid", grayscale: "Greys",
    save: "Save", name: "Name", saved: "Saved drawings", none: "No saved drawings yet",
    load: "Open", remove: "Delete", confirm_remove: "Delete this drawing?",
    save_photo: "Save photo", photo_saved: "Photo saved", overwrite: "There is already a drawing with this name. Replace it?",
    entity: "Display entity", title: "Title",
    width: "Width (empty = from the panel)", height: "Height (empty = from the panel)",
    admin_only: "Only administrators can save drawings",
    failed: "Failed",
  },
  nl: {
    pen: "Pen", eraser: "Gum", fill: "Vullen", picker: "Kleur kiezen",
    undo: "Ongedaan maken", clear: "Wissen", send: "Naar paneel sturen", sent: "Verstuurd",
    photo: "Begin met een foto", converting: "Omzetten…",
    crop: "Uitsnede", smart: "Slim", center: "Midden", fit: "Hele foto", manual: "Zelf kiezen",
    recenter: "Centreren", zoom: "Inzoomen", frame_hint: "Sleep het kader naar het deel dat je wilt.",
    colors: "Kleuren", palette: "Palet", adaptive: "Uit de foto",
    vivid: "Fel", grayscale: "Grijstinten",
    save: "Opslaan", name: "Naam", saved: "Opgeslagen tekeningen", none: "Nog geen opgeslagen tekeningen",
    load: "Openen", remove: "Verwijderen", confirm_remove: "Deze tekening verwijderen?",
    save_photo: "Foto opslaan", photo_saved: "Foto opgeslagen", overwrite: "Er is al een tekening met deze naam. Vervangen?",
    entity: "Display-entiteit", title: "Titel",
    width: "Breedte (leeg = van het paneel)", height: "Hoogte (leeg = van het paneel)",
    admin_only: "Alleen beheerders kunnen tekeningen opslaan",
    failed: "Mislukt",
  },
  de: {
    pen: "Stift", eraser: "Radierer", fill: "Füllen", picker: "Farbe aufnehmen",
    undo: "Rückgängig", clear: "Leeren", send: "An Panel senden", sent: "Gesendet",
    photo: "Mit einem Foto beginnen", converting: "Wird umgewandelt…",
    crop: "Ausschnitt", smart: "Automatisch", center: "Mitte", fit: "Ganzes Foto", manual: "Selbst wählen",
    recenter: "Zentrieren", zoom: "Zoom", frame_hint: "Ziehe den Rahmen auf den gewünschten Teil.",
    colors: "Farben", palette: "Palette", adaptive: "Aus dem Foto",
    vivid: "Kräftig", grayscale: "Graustufen",
    save: "Speichern", name: "Name", saved: "Gespeicherte Zeichnungen", none: "Noch keine Zeichnungen gespeichert",
    load: "Öffnen", remove: "Löschen", confirm_remove: "Diese Zeichnung löschen?",
    save_photo: "Foto speichern", photo_saved: "Foto gespeichert", overwrite: "Es gibt schon eine Zeichnung mit diesem Namen. Ersetzen?",
    entity: "Display-Entität", title: "Titel",
    width: "Breite (leer = vom Panel)", height: "Höhe (leer = vom Panel)",
    admin_only: "Nur Administratoren können Zeichnungen speichern",
    failed: "Fehlgeschlagen",
  },
};

function et(hass, key) {
  const lang = ((hass && hass.language) || "en").slice(0, 2);
  return (EDITOR_TEXTS[lang] || EDITOR_TEXTS.en)[key] || EDITOR_TEXTS.en[key] || key;
}

function hexToRgb(hex) {
  const v = parseInt(hex.slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}

function rgbToHex([r, g, b]) {
  return "#" + [r, g, b].map((c) => c.toString(16).padStart(2, "0")).join("");
}

/** A width x height grid of [r, g, b] pixels; pure, so it can be tested. */
class PixelGrid {
  constructor(width, height) {
    this.width = width;
    this.height = height;
    this.pixels = new Uint8ClampedArray(width * height * 3);
  }

  get(x, y) {
    const i = (y * this.width + x) * 3;
    return [this.pixels[i], this.pixels[i + 1], this.pixels[i + 2]];
  }

  set(x, y, rgb) {
    if (x < 0 || y < 0 || x >= this.width || y >= this.height) return false;
    const i = (y * this.width + x) * 3;
    const changed =
      this.pixels[i] !== rgb[0] || this.pixels[i + 1] !== rgb[1] || this.pixels[i + 2] !== rgb[2];
    this.pixels[i] = rgb[0];
    this.pixels[i + 1] = rgb[1];
    this.pixels[i + 2] = rgb[2];
    return changed;
  }

  /** Flood fill the area of one colour that holds (x, y). */
  fill(x, y, rgb) {
    const target = this.get(x, y);
    if (target.every((c, i) => c === rgb[i])) return;
    const stack = [[x, y]];
    while (stack.length) {
      const [px, py] = stack.pop();
      if (px < 0 || py < 0 || px >= this.width || py >= this.height) continue;
      const here = this.get(px, py);
      if (!here.every((c, i) => c === target[i])) continue;
      this.set(px, py, rgb);
      stack.push([px + 1, py], [px - 1, py], [px, py + 1], [px, py - 1]);
    }
  }

  clear() {
    this.pixels.fill(0);
  }

  snapshot() {
    return this.pixels.slice();
  }

  restore(snapshot) {
    this.pixels.set(snapshot);
  }

  /** RGBA data for a canvas ImageData of the same size. */
  toRgba() {
    const out = new Uint8ClampedArray(this.width * this.height * 4);
    for (let p = 0, q = 0; p < this.pixels.length; p += 3, q += 4) {
      out[q] = this.pixels[p];
      out[q + 1] = this.pixels[p + 1];
      out[q + 2] = this.pixels[p + 2];
      out[q + 3] = 255;
    }
    return out;
  }

  /** Take RGBA data of the same size; transparent pixels become black (off). */
  fromRgba(rgba) {
    for (let p = 0, q = 0; p < this.pixels.length; p += 3, q += 4) {
      const a = rgba[q + 3] / 255;
      this.pixels[p] = Math.round(rgba[q] * a);
      this.pixels[p + 1] = Math.round(rgba[q + 1] * a);
      this.pixels[p + 2] = Math.round(rgba[q + 2] * a);
    }
  }
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("Could not read the picture"));
    img.src = src;
  });
}

function readFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

/** Shrink a photo in the browser so a 12 MP phone picture uploads quickly. */
async function shrinkPhoto(dataUrl, maxSide = 1024) {
  const img = await loadImage(dataUrl);
  const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(img.width * scale));
  canvas.height = Math.max(1, Math.round(img.height * scale));
  canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.9).split(",")[1];
}

// --- choosing the part of a photo --------------------------------------------

/**
 * Where the integration cuts a photo (pixelart._crop_to_shape with a focus):
 * the largest window of the panel's shape, divided by the zoom, centred on
 * the focus and kept inside the photo. Pure; in photo pixels.
 */
function frameRect(imgW, imgH, ratio, frame = {}) {
  let w = imgW;
  let h = imgH;
  if (imgW / imgH > ratio) w = imgH * ratio; else h = imgW / ratio;
  const zoom = Math.max(1, Number(frame.zoom) || 1);
  w /= zoom;
  h /= zoom;
  const fx = frame.focus_x ?? 0.5;
  const fy = frame.focus_y ?? 0.5;
  return {
    left: Math.max(0, Math.min(imgW - w, fx * imgW - w / 2)),
    top: Math.max(0, Math.min(imgH - h, fy * imgH - h / 2)),
    width: w,
    height: h,
  };
}

/** The focus that puts a window of this size at (left, top). Pure. */
function frameFocus(imgW, imgH, rect) {
  return {
    focus_x: Math.round(((rect.left + rect.width / 2) / imgW) * 1000) / 1000,
    focus_y: Math.round(((rect.top + rect.height / 2) / imgH) * 1000) / 1000,
  };
}

/**
 * <ble-led-pixel-photo-frame>: a photo with a frame in the panel's shape on
 * it. Drag the frame (or tap where it should go), zoom in, or centre it.
 * Properties: src, ratio (width / height), value {focus_x, focus_y, zoom},
 * hass (for the language). Fires "frame-changed" with the new value.
 */
class BleLedPixelPhotoFrame extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._value = { focus_x: 0.5, focus_y: 0.5, zoom: 1 };
    this._ratio = 4;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._built) this._build();
    this.shadowRoot.querySelectorAll("[data-t]").forEach((el) => { el.textContent = et(hass, el.dataset.t); });
  }
  set ratio(r) { this._ratio = r > 0 ? r : 4; this._draw(); }
  set value(v) { this._value = { focus_x: 0.5, focus_y: 0.5, zoom: 1, ...(v || {}) }; this._draw(); }
  get value() { return { ...this._value }; }
  set src(src) {
    if (!this._built) this._build();
    this._img.src = src || "";
    this.shadowRoot.querySelector(".wrap").hidden = !src;
  }

  connectedCallback() { if (!this._built) this._build(); }

  _build() {
    this._built = true;
    const h = this._hass;
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; }
        .wrap { display: flex; flex-direction: column; gap: 8px; margin: 8px 0; }
        .stage { position: relative; align-self: center; overflow: hidden; border-radius: 8px;
          touch-action: none; user-select: none; cursor: crosshair; max-width: 100%; }
        img { display: block; max-width: 100%; max-height: 260px; pointer-events: none; }
        .win { position: absolute; border: 2px solid #fff; border-radius: 2px; cursor: move;
          box-shadow: 0 0 0 9999px rgba(0,0,0,.6), 0 0 0 1px rgba(0,0,0,.6) inset; }
        .ctl { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--secondary-text-color); }
        .ctl input { flex: 1; accent-color: var(--primary-color); }
        button { font: inherit; font-size: 13px; padding: 6px 10px; border-radius: 8px; cursor: pointer;
          border: 1px solid var(--divider-color, #555); background: none; color: var(--primary-text-color); }
        .hint { font-size: 12px; color: var(--secondary-text-color); }
      </style>
      <div class="wrap" hidden>
        <div class="hint" data-t="frame_hint">${et(h, "frame_hint")}</div>
        <div class="stage"><img alt=""><div class="win"></div></div>
        <div class="ctl"><span data-t="zoom">${et(h, "zoom")}</span>
          <input type="range" min="1" max="4" step="0.1" value="1">
          <button type="button" data-t="recenter">${et(h, "recenter")}</button></div>
      </div>`;
    this._img = this.shadowRoot.querySelector("img");
    this._win = this.shadowRoot.querySelector(".win");
    this._zoom = this.shadowRoot.querySelector("input");
    this._img.addEventListener("load", () => this._draw());
    this._zoom.addEventListener("input", () => { this._value.zoom = Number(this._zoom.value); this._draw(); });
    this._zoom.addEventListener("change", () => this._changed());
    this.shadowRoot.querySelector("button").addEventListener("click", () => {
      this._value = { ...this._value, focus_x: 0.5, focus_y: 0.5 };
      this._draw();
      this._changed();
    });
    const stage = this.shadowRoot.querySelector(".stage");
    let drag = null;
    stage.addEventListener("pointerdown", (ev) => {
      const nat = this._natural();
      if (!nat) return;
      const scale = this._img.clientWidth / nat.w;
      let rect = frameRect(nat.w, nat.h, this._ratio, this._value);
      if (ev.target !== this._win) {
        // Tapped beside the frame: move it there first.
        const box = stage.getBoundingClientRect();
        rect = { ...rect, left: (ev.clientX - box.left) / scale - rect.width / 2, top: (ev.clientY - box.top) / scale - rect.height / 2 };
        this._moveTo(rect, nat);
        rect = frameRect(nat.w, nat.h, this._ratio, this._value);
      }
      drag = { x: ev.clientX, y: ev.clientY, rect, scale, nat };
      stage.setPointerCapture(ev.pointerId);
    });
    stage.addEventListener("pointermove", (ev) => {
      if (!drag) return;
      this._moveTo({
        ...drag.rect,
        left: drag.rect.left + (ev.clientX - drag.x) / drag.scale,
        top: drag.rect.top + (ev.clientY - drag.y) / drag.scale,
      }, drag.nat);
    });
    const end = () => { if (drag) { drag = null; this._changed(); } };
    stage.addEventListener("pointerup", end);
    stage.addEventListener("pointercancel", end);
  }

  _natural() {
    const w = this._img && this._img.naturalWidth;
    const h = this._img && this._img.naturalHeight;
    return w && h ? { w, h } : null;
  }

  _moveTo(rect, nat) {
    const left = Math.max(0, Math.min(nat.w - rect.width, rect.left));
    const top = Math.max(0, Math.min(nat.h - rect.height, rect.top));
    this._value = { ...this._value, ...frameFocus(nat.w, nat.h, { ...rect, left, top }) };
    this._draw();
  }

  _draw() {
    if (!this._built) return;
    this._zoom.value = this._value.zoom;
    const nat = this._natural();
    if (!nat || !this._img.clientWidth) return;
    const scale = this._img.clientWidth / nat.w;
    const r = frameRect(nat.w, nat.h, this._ratio, this._value);
    Object.assign(this._win.style, {
      left: `${r.left * scale}px`, top: `${r.top * scale}px`,
      width: `${r.width * scale}px`, height: `${r.height * scale}px`,
    });
  }

  _changed() {
    this.dispatchEvent(new CustomEvent("frame-changed", { detail: { value: this.value }, bubbles: true, composed: true }));
  }
}

if (!customElements.get("ble-led-pixel-photo-frame")) {
  customElements.define("ble-led-pixel-photo-frame", BleLedPixelPhotoFrame);
}

class BleLedPixelEditorCard extends HTMLElement {
  constructor() {
    super();
    this._tool = "pen";
    this._color = "#ff0000";
    this._history = [];
    this._grid = null;
    this._drawings = null;
    this._photoOptions = { crop: "manual", colors: 16, palette: "adaptive" };
    this._photoData = null;
    this._frame = { focus_x: 0.5, focus_y: 0.5, zoom: 1 };
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Choose the Display entity of a panel or a group");
    }
    this._config = config;
    this._built = false;
    if (this._hass) this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    const size = this._size();
    if (!this._grid || this._grid.width !== size[0] || this._grid.height !== size[1]) {
      this._grid = new PixelGrid(size[0], size[1]);
      this._history = [];
      this._built = false;
    }
    if (!this._built) this._render();
    if (first) this._loadDrawings();
  }

  getCardSize() {
    return 6;
  }

  static getConfigElement() {
    return document.createElement("ble-led-pixel-editor-card-editor");
  }

  static getStubConfig(hass) {
    const entityId = Object.keys(hass.entities || {}).find((id) => {
      const e = hass.entities[id];
      return id.startsWith("text.") && e.platform === "ble_led_pixel" && id.endsWith("_display");
    });
    return { entity: entityId || "" };
  }

  /** Panel size: from the card's config, else the device's Preview entity. */
  _size() {
    const cfg = this._config || {};
    let width = parseInt(cfg.width, 10);
    let height = parseInt(cfg.height, 10);
    if (!(width > 0 && height > 0) && this._hass) {
      const preview = this._previewEntity();
      const attrs = preview ? this._hass.states[preview].attributes : {};
      width = width > 0 ? width : parseInt(attrs.width, 10);
      height = height > 0 ? height : parseInt(attrs.height, 10);
    }
    return [width > 0 ? Math.min(width, 256) : 64, height > 0 ? Math.min(height, 64) : 16];
  }

  _previewEntity() {
    const hass = this._hass;
    const entry = hass.entities && hass.entities[this._config.entity];
    if (!entry || !entry.device_id) return null;
    return Object.keys(hass.entities).find((id) => {
      const e = hass.entities[id];
      return id.startsWith("image.") && e.device_id === entry.device_id && hass.states[id];
    }) || null;
  }

  _render() {
    if (!this._hass || !this._config || !this._grid) return;
    const h = this._hass;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const title = this._config.title || "";
    const tools = ["pen", "eraser", "fill", "picker"];
    this.shadowRoot.innerHTML = `
      <style>
        ha-card { padding: 12px; }
        .title { font-size: 1.1em; margin: 0 0 8px; }
        .board { background: #111; border-radius: 6px; padding: 6px; touch-action: none; }
        canvas.grid { width: 100%; image-rendering: pixelated; display: block; cursor: crosshair; }
        .row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-top: 8px; }
        button { font: inherit; padding: 4px 10px; border-radius: 6px; cursor: pointer;
          border: 1px solid var(--divider-color, #888); background: var(--card-background-color, #fff);
          color: var(--primary-text-color, #000); }
        button.on { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
        button.primary { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); border: none; }
        .sw { width: 22px; height: 22px; border-radius: 4px; border: 2px solid transparent; padding: 0; }
        .sw.on { border-color: var(--primary-text-color, #000); }
        input[type=color] { width: 34px; height: 26px; padding: 0; border: none; background: none; }
        input[type=text], select, input[type=number] { font: inherit; padding: 3px 6px; }
        details { margin-top: 10px; }
        .status { min-height: 1.2em; font-size: 0.9em; color: var(--secondary-text-color, #666); margin-top: 6px; }
        .drawings { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }
        .drawing { display: flex; flex-direction: column; align-items: center; gap: 2px; font-size: 0.85em; }
        .drawing img { image-rendering: pixelated; background: #111; height: 24px; cursor: pointer; }
        .drawing button { padding: 0 6px; font-size: 0.85em; }
      </style>
      <ha-card>
        ${title ? `<div class="title">${title.replace(/</g, "&lt;")}</div>` : ""}
        <div class="board"><canvas class="grid"></canvas></div>
        <div class="row tools">
          ${tools.map((tool) => `<button data-tool="${tool}" class="${tool === this._tool ? "on" : ""}">${et(h, tool)}</button>`).join("")}
          <button data-act="undo">${et(h, "undo")}</button>
          <button data-act="clear">${et(h, "clear")}</button>
        </div>
        <div class="row colors">
          ${SWATCHES.map((c) => `<button class="sw ${c === this._color ? "on" : ""}" data-color="${c}" style="background:${c}"></button>`).join("")}
          <input type="color" value="${this._color}">
        </div>
        <div class="row">
          <button class="primary" data-act="send">${et(h, "send")}</button>
          <input type="text" class="name" placeholder="${et(h, "name")}" size="12">
          <button data-act="save">${et(h, "save")}</button>
        </div>
        <div class="status"></div>
        <details class="photo">
          <summary>${et(h, "photo")}</summary>
          <div class="row">
            <input type="file" accept="image/*">
          </div>
          <div class="row">
            <label>${et(h, "crop")}
              <select data-opt="crop">
                ${["manual", "smart", "fit"].map((v) => `<option value="${v}" ${this._photoOptions.crop === v ? "selected" : ""}>${et(h, v)}</option>`).join("")}
              </select></label>
            <label>${et(h, "palette")}
              <select data-opt="palette">
                ${["adaptive", "vivid", "grayscale"].map((v) => `<option value="${v}" ${this._photoOptions.palette === v ? "selected" : ""}>${et(h, v)}</option>`).join("")}
              </select></label>
            <label>${et(h, "colors")}
              <input type="number" data-opt="colors" min="2" max="64" value="${this._photoOptions.colors}" style="width:4em"></label>
          </div>
          <ble-led-pixel-photo-frame></ble-led-pixel-photo-frame>
          <div class="row photo-save" hidden>
            <input type="text" class="photo-name" placeholder="${et(h, "name")}" size="12">
            <button class="primary" data-act="save-photo">${et(h, "save_photo")}</button>
          </div>
        </details>
        <details class="saved" open>
          <summary>${et(h, "saved")}</summary>
          <div class="drawings"></div>
        </details>
      </ha-card>`;
    this._built = true;
    this._canvas = this.shadowRoot.querySelector("canvas.grid");
    this._wire();
    this._paint();
    this._showDrawings();
  }

  _wire() {
    const root = this.shadowRoot;
    root.querySelectorAll("[data-tool]").forEach((b) =>
      b.addEventListener("click", () => {
        this._tool = b.dataset.tool;
        root.querySelectorAll("[data-tool]").forEach((o) => o.classList.toggle("on", o === b));
      }));
    root.querySelectorAll("[data-color]").forEach((b) =>
      b.addEventListener("click", () => this._setColor(b.dataset.color)));
    root.querySelector("input[type=color]").addEventListener("input", (ev) => this._setColor(ev.target.value));
    root.querySelector("[data-act=undo]").addEventListener("click", () => this._undo());
    root.querySelector("[data-act=clear]").addEventListener("click", () => {
      this._remember();
      this._grid.clear();
      this._paint();
    });
    root.querySelector("[data-act=send]").addEventListener("click", () => this._send());
    const save = root.querySelector("[data-act=save]");
    if (save) save.addEventListener("click", () => this._save());
    root.querySelector("[data-act=save-photo]").addEventListener("click", () => this._save("input.photo-name"));
    root.querySelector("input[type=file]").addEventListener("change", (ev) => this._photo(ev.target));
    root.querySelectorAll("[data-opt]").forEach((el) =>
      el.addEventListener("change", () => {
        this._photoOptions[el.dataset.opt] = el.type === "number" ? parseInt(el.value, 10) || 16 : el.value;
        this._showFrame();
        if (this._photoData) this._convert();
      }));
    const frame = root.querySelector("ble-led-pixel-photo-frame");
    frame.hass = this._hass;
    frame.addEventListener("frame-changed", (ev) => {
      this._frame = ev.detail.value;
      if (this._photoOptions.crop !== "manual") {
        // Moving the frame means: this part, not the automatic choice.
        this._photoOptions.crop = "manual";
        root.querySelector('[data-opt="crop"]').value = "manual";
      }
      if (this._photoData) this._convert();
    });

    const canvas = this._canvas;
    let drawing = false;
    const cell = (ev) => {
      const rect = canvas.getBoundingClientRect();
      return [
        Math.floor(((ev.clientX - rect.left) / rect.width) * this._grid.width),
        Math.floor(((ev.clientY - rect.top) / rect.height) * this._grid.height),
      ];
    };
    canvas.addEventListener("pointerdown", (ev) => {
      ev.preventDefault();
      const [x, y] = cell(ev);
      if (this._tool === "picker") {
        this._setColor(rgbToHex(this._grid.get(x, y)));
        return;
      }
      this._remember();
      if (this._tool === "fill") {
        this._grid.fill(x, y, hexToRgb(this._color));
        this._paint();
        return;
      }
      drawing = true;
      canvas.setPointerCapture(ev.pointerId);
      this._stroke(x, y);
    });
    canvas.addEventListener("pointermove", (ev) => {
      if (!drawing) return;
      const [x, y] = cell(ev);
      this._stroke(x, y);
    });
    const stop = () => { drawing = false; };
    canvas.addEventListener("pointerup", stop);
    canvas.addEventListener("pointercancel", stop);
  }

  _setColor(color) {
    this._color = color;
    if (this._tool === "eraser" || this._tool === "picker") this._tool = "pen";
    const root = this.shadowRoot;
    root.querySelectorAll("[data-color]").forEach((b) => b.classList.toggle("on", b.dataset.color === color));
    root.querySelectorAll("[data-tool]").forEach((b) => b.classList.toggle("on", b.dataset.tool === this._tool));
    root.querySelector("input[type=color]").value = color;
  }

  _stroke(x, y) {
    const rgb = this._tool === "eraser" ? [0, 0, 0] : hexToRgb(this._color);
    if (this._grid.set(x, y, rgb)) this._paint();
  }

  _remember() {
    this._history.push(this._grid.snapshot());
    if (this._history.length > 50) this._history.shift();
  }

  _undo() {
    const last = this._history.pop();
    if (last) {
      this._grid.restore(last);
      this._paint();
    }
  }

  /** Draw the grid as LEDs: each pixel a dot with a small gap. */
  _paint() {
    const { width, height } = this._grid;
    const scale = 12;
    const canvas = this._canvas;
    canvas.width = width * scale;
    canvas.height = height * scale;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#111";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const [r, g, b] = this._grid.get(x, y);
        ctx.fillStyle = r || g || b ? `rgb(${r},${g},${b})` : "#222";
        ctx.fillRect(x * scale + 1, y * scale + 1, scale - 2, scale - 2);
      }
    }
  }

  _status(text) {
    const el = this.shadowRoot && this.shadowRoot.querySelector(".status");
    if (el) el.textContent = text || "";
  }

  /** The drawing as a PNG, base64 without the data: prefix. */
  _png() {
    const { width, height } = this._grid;
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    ctx.putImageData(new ImageData(this._grid.toRgba(), width, height), 0, 0);
    return canvas.toDataURL("image/png").split(",")[1];
  }

  /** Put a picture (base64 PNG) into the grid, scaled to the panel if needed. */
  async _loadPicture(base64) {
    const img = await loadImage(`data:image/png;base64,${base64}`);
    const { width, height } = this._grid;
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(img, 0, 0, width, height);
    this._remember();
    this._grid.fromRgba(ctx.getImageData(0, 0, width, height).data);
    this._paint();
  }

  async _send() {
    this._status("…");
    try {
      await this._hass.callService(
        "ble_led_pixel", "send_image_data",
        { data: this._png(), resize_method: "fit" },
        { entity_id: this._config.entity },
      );
      this._status(et(this._hass, "sent"));
    } catch (err) {
      this._status(`${et(this._hass, "failed")}: ${err.message || err}`);
    }
  }

  async _photo(input) {
    const file = input.files && input.files[0];
    if (!file) return;
    try {
      this._photoData = await shrinkPhoto(await readFile(file));
    } catch (err) {
      this._status(`${et(this._hass, "failed")}: ${err.message || err}`);
      return;
    }
    this._frame = { focus_x: 0.5, focus_y: 0.5, zoom: 1 };
    this._showFrame();
    // A clear way to keep the photo: name it (from the file) and save.
    const row = this.shadowRoot.querySelector(".photo-save");
    const name = row.querySelector("input.photo-name");
    if (!name.value) name.value = file.name.replace(/\.[^.]*$/, "").toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^[-_]+|[-_]+$/g, "").slice(0, 40);
    row.hidden = false;
    await this._convert();
  }

  /** The frame on the photo, only while choosing the part by hand. */
  _showFrame() {
    const frame = this.shadowRoot.querySelector("ble-led-pixel-photo-frame");
    if (!frame) return;
    frame.hass = this._hass;
    frame.ratio = this._grid.width / this._grid.height;
    frame.value = this._frame;
    frame.src = this._photoData && this._photoOptions.crop !== "fit" ? `data:image/jpeg;base64,${this._photoData}` : "";
  }

  async _convert() {
    this._status(et(this._hass, "converting"));
    const savePhoto = this.shadowRoot.querySelector("[data-act=save-photo]");
    if (savePhoto) savePhoto.disabled = true;
    const { crop, ...rest } = this._photoOptions;
    const body = { data: this._photoData, width: this._grid.width, height: this._grid.height, ...rest };
    if (crop === "manual") Object.assign(body, { crop: "center" }, this._frame);
    else body.crop = crop;
    try {
      const result = await this._hass.callApi("POST", "ble_led_pixel/pixelart", body);
      await this._loadPicture(result.data);
      this._status("");
    } catch (err) {
      this._status(`${et(this._hass, "failed")}: ${err.message || err.body?.message || err}`);
    }
    if (savePhoto) savePhoto.disabled = false;
  }

  async _loadDrawings() {
    try {
      const result = await this._hass.callApi("GET", "ble_led_pixel/drawings");
      this._drawings = result.drawings || [];
    } catch (err) {
      this._drawings = [];
    }
    this._showDrawings();
  }

  _showDrawings() {
    const box = this.shadowRoot && this.shadowRoot.querySelector(".drawings");
    if (!box || this._drawings === null) return;
    const h = this._hass;
    if (!this._drawings.length) {
      box.textContent = et(h, "none");
      return;
    }
    box.innerHTML = "";
    for (const d of this._drawings) {
      const item = document.createElement("div");
      item.className = "drawing";
      const img = document.createElement("img");
      img.src = `data:image/png;base64,${d.data}`;
      img.title = `${et(h, "load")}: ${d.name}`;
      img.addEventListener("click", () => {
        this._loadPicture(d.data);
        const name = this.shadowRoot.querySelector("input.name");
        if (name) name.value = d.name;
      });
      const label = document.createElement("span");
      label.textContent = d.name;
      item.append(img, label);
      {
        const del = document.createElement("button");
        del.textContent = et(h, "remove");
        del.addEventListener("click", async () => {
          if (!confirm(et(h, "confirm_remove"))) return;
          await h.callApi("DELETE", `ble_led_pixel/drawings?name=${encodeURIComponent(d.name)}`);
          this._loadDrawings();
        });
        item.append(del);
      }
      box.append(item);
    }
  }

  async _save(field = "input.name") {
    const h = this._hass;
    const name = (this.shadowRoot.querySelector(field).value || "").trim();
    if (!name) {
      this._status(et(h, "name"));
      return;
    }
    if ((this._drawings || []).some((x) => x.name === name) && !confirm(et(h, "overwrite"))) return;
    try {
      const result = await h.callApi("POST", "ble_led_pixel/drawings", { name, data: this._png() });
      this._status(`${et(h, field === "input.name" ? "save" : "photo_saved")}: ${result.name}`);
      this._loadDrawings();
    } catch (err) {
      this._status(`${et(h, "failed")}: ${err.body?.message || err.message || err}`);
    }
  }
}

class BleLedPixelEditorCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    const h = this._hass;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => et(h, s.name === "entity" ? "entity" : s.name);
      this._form.addEventListener("value-changed", (ev) => {
        this._config = ev.detail.value;
        this.dispatchEvent(new CustomEvent("config-changed", {
          detail: { config: this._config }, bubbles: true, composed: true,
        }));
      });
      this.append(this._form);
    }
    this._form.hass = h;
    this._form.data = this._config;
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { domain: "text", integration: "ble_led_pixel" } } },
      { name: "title", selector: { text: {} } },
      { name: "width", selector: { number: { min: 8, max: 256, mode: "box" } } },
      { name: "height", selector: { number: { min: 8, max: 64, mode: "box" } } },
    ];
  }
}

if (!customElements.get(EDITOR_CARD_TYPE)) {
  customElements.define(EDITOR_CARD_TYPE, BleLedPixelEditorCard);
  customElements.define("ble-led-pixel-editor-card-editor", BleLedPixelEditorCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: EDITOR_CARD_TYPE,
    name: "BLE LED Pixel Editor",
    description: "Draw on an LED panel or start from a photo, then send it.",
    preview: false,
  });
}

globalThis.__bleLedPixelEditorCard = { PixelGrid, hexToRgb, rgbToHex, frameRect, frameFocus, EDITOR_VERSION };
