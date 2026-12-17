/*
 * BLE LED Pixel Display: the "LED Panels" page in the sidebar.
 *
 * Added by the integration as soon as a panel or group is set up.
 *
 *   Displays   a card per panel and group: live preview, on/off, carousel.
 *              A card opens the display's own page with its controls, its
 *              layout (groups) or rotation (panels), the carousel, the wake
 *              light and notifications.
 *   Draw       the pixel editor and the saved drawings.
 *
 * Carousel screens are made from "widgets" -- a sensor value, energy, the
 * weather, the next calendar event, a clock, text, a drawing, a photo -- with
 * entity pickers and an optional condition, so nobody has to write YAML or
 * templates. The page turns a widget into an ordinary carousel screen (an
 * action with data and a show_if template) and keeps the widget with it, so
 * it opens in the same form again.
 *
 * Reads GET /api/ble_led_pixel/overview; changes things only through the
 * integration's entities, actions and POST /api/ble_led_pixel/group_layout.
 */

const PANEL_VERSION = "2.7.0";

// --- texts -------------------------------------------------------------------

const PANEL_TEXTS = {
  en: {
    title: "LED Panels", displays: "Displays", draw: "Draw", add: "Add panel or group",
    panels: "Panels", groups: "Groups", carousel_running: "Carousel on", wake_on: "Wake light",
    panel: "Panel", group: "Group", on: "On", off: "Off", offline: "Offline",
    mirror: "Mirror", span_horizontal: "Side by side", span_vertical: "Stacked", span_grid: "2×2 grid",
    now: "Now", nothing_yet: "Nothing shown yet", back: "Back",
    control: "Control", power: "Power", brightness: "Brightness",
    show: "Show", text_placeholder: "Type text, templates allowed",
    layout: "Layout", layout_hint: "How the panels hang together. Saving reloads the group.",
    save: "Save", saved: "Saved", rotation: "Rotation",
    resync: "Resync", resync_hint: "Panels drifted apart? Sends what is shown to all of them at once.", resynced: "Sent again to all panels",
    rotation_hint: "Turns everything this panel shows, e.g. when it hangs upside down.",
    pos_left: "Left", pos_right: "Right", pos_top: "Top", pos_bottom: "Bottom",
    pos_tl: "Top left", pos_tr: "Top right", pos_bl: "Bottom left", pos_br: "Bottom right", pos_n: "Position",
    carousel: "Carousel", carousel_hint: "Screens take turns. Notifications and the wake light go first.",
    no_screens: "No screens yet.", add_screen: "Add screen", next_screen: "Next",
    seconds: "s", only_if: "only if",
    wake: "Wake light", wake_hint: "Red while it is too early to get up, green when it is time.",
    days: "Days", red_from: "Red from", green_from: "Green from", off_at: "Off at",
    turn_off_end: "Switch off afterwards", auto: "Auto", red: "Red", green: "Green",
    wake_by_hand: "set by hand, until the schedule changes something",
    fill: "Comes on", fill_in: "in", minutes: "min", strength: "Colour strength",
    strength_hint: "Dims the colours themselves, darker than the lowest brightness.",
    ramp: "Brightness builds up", ramp_hint: "On the wake light's days, separate from its colours.",
    ramp_start: "From", ramp_takes: "takes", ramp_from_to: "Brightness", ramp_down: "Light to dark",
    ramp_down_hint: "The other way round, then the panel goes off: a night light that slowly goes out.",
    ramp_now: "now",
    walkers: "Animals", walkers_hint: "Now and then an animal walks across what the panel shows.",
    walk_between: "Between", walk_every: "Every", walk_to: "to", walk_now: "Walk now",
    walk_drawings: "Own drawings", walk_drawings_hint: "Lit pixels walk along; black is see-through. Draw one under Draw.",
    walk_none: "No drawings yet.", walk_next: "next around",
    walk_keep: "Keep the picture behind", walk_keep_hint: "Off: the other LEDs go dark while an animal walks by.",
    settings: "Settings", doing: "What it does", act_none: "Nothing planned: it shows what you send.",
    act_off: "Switched off", act_screens: "screens", act_queued: "notifications waiting", every_day: "every day",
    off_hint: "Off. Switch it on to see its settings.", by_hand: "by hand", ramp_short: "Ramp",
    tr_text: "Also for text you send", tr_text_hint: "Text typed under Control, or set by an automation, changes with this transition. Notifications always do.",
    style_hint2: "How the panel changes from one picture to the next, and the colours screens use.",
    an_rabbit: "Rabbit", an_frog: "Frog", an_bee: "Bee", an_duck: "Duck", an_horse: "Horse",
    fx_instant: "At once", fx_fade: "Slowly brighter", fx_left_to_right: "Bar, left to right",
    fx_right_to_left: "Bar, right to left", fx_bottom_up: "Rising from below", fx_center_out: "Circle, inside out",
    fx_outside_in: "From the edges inwards", fx_sunrise: "Sunrise", fx_sparkle: "Pixel by pixel",
    notifications: "Notifications", notify_placeholder: "Message", send: "Send", dismiss_all: "Clear all",
    low: "Low", normal: "Normal", high: "High", critical: "Critical",
    open_editor: "Open the pixel editor",
    choose_widget: "What should the screen show?", edit_screen: "Edit screen",
    w_sensor: "Sensor value", w_sensor_d: "Any entity, with icon and unit",
    w_energy: "Energy", w_energy_d: "Power use, energy today, price",
    w_weather: "Weather", w_weather_d: "Icon and temperature",
    w_calendar: "Calendar", w_calendar_d: "The next appointment",
    w_clock: "Clock", w_clock_d: "Time, optionally with the date",
    w_text: "Text", w_text_d: "Your own text",
    w_drawing: "Drawing", w_drawing_d: "A saved drawing or photo",
    w_photo: "Photo", w_photo_d: "From Media, as pixel art",
    w_album: "Photo album", w_album_d: "Your photos, a different one each time",
    style: "Style", style_hint: "How screens change into each other, and the colours they use.",
    transition: "Transition", theme: "Colour theme", own_colors: "Own colours", use_theme: "Theme", own: "Own",
    as_carousel: "As the carousel", role_text: "Text", role_icon: "Icons", role_background: "Background", role_accent: "Accent",
    tr_none: "None", tr_random: "Different each time", tr_flip: "Flip clock", tr_dissolve: "Pixel by pixel",
    tr_rain: "Raining in", tr_push: "Push aside", tr_slide_up: "Slide up", tr_wipe: "Loading bar", tr_circle: "Circle", tr_fade: "Fade",
    th_classic: "Classic", th_ocean: "Ocean", th_sunset: "Sunset", th_forest: "Forest", th_neon: "Neon", th_candy: "Candy",
    th_night: "Night (dim)", th_custom: "Own",
    theme_hint: "Screens set to Theme use these colours. Keep the background dark: every lit pixel gives light.",
    album_hint: "Tap photos to put them in the album; they come in the order you tap them.",
    add_photo: "Add photo", photo_name: "Name", save_photo: "Save photo", converting: "Converting…",
    photo_saved: "Photo saved", need_photo: "Choose at least one photo", no_photos: "No saved photos yet: add one.",
    overwrite: "There is already a picture with this name. Replace it?",
    w_advanced: "Advanced", w_advanced_d: "Any action with JSON data",
    name: "Name", duration: "Seconds", entity: "Entity", icon: "Icon", label: "Label", unit: "Unit",
    decimals: "Decimals", color: "Colour", condition: "Show", always: "Always", when: "Only when",
    is_on: "is on", is_off: "is off", value: "value", with_date: "With date", scroll: "Scroll",
    text: "Text", drawing: "Drawing", media: "Media id or URL", action: "Action", data: "Data (JSON)",
    delete: "Delete", cancel: "Cancel", up: "Up", down: "Down",
    confirm_delete: "Delete this screen?", bad_json: "The data is not valid JSON", need_entity: "Choose an entity first",
    no_displays: "No panels yet.", failed: "Failed", sent: "Sent", canvas: "Canvas",
  },
  nl: {
    title: "LED-panelen", displays: "Schermen", draw: "Tekenen", add: "Paneel of groep toevoegen",
    panels: "Panelen", groups: "Groepen", carousel_running: "Carrousel aan", wake_on: "Wekker",
    panel: "Paneel", group: "Groep", on: "Aan", off: "Uit", offline: "Offline",
    mirror: "Gespiegeld", span_horizontal: "Naast elkaar", span_vertical: "Boven elkaar", span_grid: "2×2-raster",
    now: "Nu", nothing_yet: "Nog niets getoond", back: "Terug",
    control: "Bediening", power: "Aan/uit", brightness: "Helderheid",
    show: "Tonen", text_placeholder: "Typ tekst, templates mogen",
    layout: "Indeling", layout_hint: "Hoe de panelen samen hangen. Opslaan laadt de groep opnieuw.",
    save: "Opslaan", saved: "Opgeslagen", rotation: "Draaiing",
    resync: "Gelijkzetten", resync_hint: "Lopen de panelen uit de pas? Stuurt wat er staat opnieuw naar alle panelen tegelijk.", resynced: "Opnieuw naar alle panelen gestuurd",
    rotation_hint: "Draait alles wat dit paneel toont, bijvoorbeeld als het ondersteboven hangt.",
    pos_left: "Links", pos_right: "Rechts", pos_top: "Boven", pos_bottom: "Onder",
    pos_tl: "Linksboven", pos_tr: "Rechtsboven", pos_bl: "Linksonder", pos_br: "Rechtsonder", pos_n: "Positie",
    carousel: "Carrousel", carousel_hint: "Schermen wisselen elkaar af. Meldingen en de wekker gaan voor.",
    no_screens: "Nog geen schermen.", add_screen: "Scherm toevoegen", next_screen: "Volgende",
    seconds: "s", only_if: "alleen als",
    wake: "Wekker", wake_hint: "Rood als het nog te vroeg is om op te staan, groen als het mag.",
    days: "Dagen", red_from: "Rood vanaf", green_from: "Groen vanaf", off_at: "Uit om",
    turn_off_end: "Daarna uitzetten", auto: "Auto", red: "Rood", green: "Groen",
    wake_by_hand: "met de hand gezet, tot het schema weer iets verandert",
    fill: "Gaat aan", fill_in: "in", minutes: "min", strength: "Kleursterkte",
    strength_hint: "Dimt de kleuren zelf, donkerder dan de laagste helderheid.",
    ramp: "Helderheid opbouwen", ramp_hint: "Op de dagen van de wekker, los van de kleuren.",
    ramp_start: "Vanaf", ramp_takes: "duurt", ramp_from_to: "Helderheid", ramp_down: "Van licht naar donker",
    ramp_down_hint: "Andersom, en daarna gaat het paneel uit: een nachtlampje dat langzaam uitgaat.",
    ramp_now: "nu",
    walkers: "Diertjes", walkers_hint: "Af en toe loopt er een diertje over wat het paneel laat zien.",
    walk_between: "Tussen", walk_every: "Elke", walk_to: "tot", walk_now: "Nu laten lopen",
    walk_drawings: "Eigen tekeningen", walk_drawings_hint: "De verlichte pixels lopen mee; zwart is doorzichtig. Teken er een onder Tekenen.",
    walk_none: "Nog geen tekeningen.", walk_next: "volgende rond",
    walk_keep: "Beeld erachter laten staan", walk_keep_hint: "Uit: de andere ledjes gaan uit als er een diertje langskomt.",
    settings: "Instellingen", doing: "Wat hij doet", act_none: "Niets ingepland: hij laat zien wat je stuurt.",
    act_off: "Uitgeschakeld", act_screens: "schermen", act_queued: "meldingen in de wachtrij", every_day: "elke dag",
    off_hint: "Uit. Zet hem aan om de instellingen te zien.", by_hand: "met de hand", ramp_short: "Opbouwen",
    tr_text: "Ook bij tekst die je stuurt", tr_text_hint: "Tekst die je bij Bediening typt, of die een automatisering stuurt, komt met deze overgang in beeld. Meldingen altijd.",
    style_hint2: "Hoe het paneel van het ene beeld naar het volgende gaat, en welke kleuren schermen gebruiken.",
    an_rabbit: "Konijn", an_frog: "Kikker", an_bee: "Bij", an_duck: "Eend", an_horse: "Paard",
    fx_instant: "In één keer", fx_fade: "Langzaam feller", fx_left_to_right: "Laadbalk, links naar rechts",
    fx_right_to_left: "Laadbalk, rechts naar links", fx_bottom_up: "Van onder naar boven", fx_center_out: "Cirkel, van binnen naar buiten",
    fx_outside_in: "Van buiten naar binnen", fx_sunrise: "Zonsopkomst", fx_sparkle: "Pixel voor pixel",
    notifications: "Meldingen", notify_placeholder: "Bericht", send: "Versturen", dismiss_all: "Alles wissen",
    low: "Laag", normal: "Normaal", high: "Hoog", critical: "Kritiek",
    open_editor: "Tekenaar openen",
    choose_widget: "Wat moet het scherm tonen?", edit_screen: "Scherm aanpassen",
    w_sensor: "Sensorwaarde", w_sensor_d: "Elke entiteit, met icoon en eenheid",
    w_energy: "Energie", w_energy_d: "Stroomverbruik, energie vandaag, prijs",
    w_weather: "Weer", w_weather_d: "Icoon en temperatuur",
    w_calendar: "Agenda", w_calendar_d: "De eerstvolgende afspraak",
    w_clock: "Klok", w_clock_d: "Tijd, eventueel met datum",
    w_text: "Tekst", w_text_d: "Je eigen tekst",
    w_drawing: "Tekening", w_drawing_d: "Een opgeslagen tekening of foto",
    w_photo: "Foto", w_photo_d: "Uit Media, als pixelart",
    w_album: "Fotoalbum", w_album_d: "Je eigen foto's, elke keer een andere",
    style: "Stijl", style_hint: "Hoe schermen in elkaar overgaan, en welke kleuren ze gebruiken.",
    transition: "Overgang", theme: "Kleurthema", own_colors: "Eigen kleuren", use_theme: "Thema", own: "Eigen",
    as_carousel: "Zoals de carrousel", role_text: "Tekst", role_icon: "Iconen", role_background: "Achtergrond", role_accent: "Accent",
    tr_none: "Geen", tr_random: "Elke keer anders", tr_flip: "Klapklok", tr_dissolve: "Pixel voor pixel",
    tr_rain: "Inregenen", tr_push: "Opzij duwen", tr_slide_up: "Omhoog schuiven", tr_wipe: "Laadbalk", tr_circle: "Cirkel", tr_fade: "Vervagen",
    th_classic: "Klassiek", th_ocean: "Oceaan", th_sunset: "Zonsondergang", th_forest: "Bos", th_neon: "Neon", th_candy: "Snoep",
    th_night: "Nacht (gedimd)", th_custom: "Eigen",
    theme_hint: "Schermen op Thema gebruiken deze kleuren. Houd de achtergrond donker: elke brandende pixel geeft licht.",
    album_hint: "Tik foto's aan om ze in het album te zetten; ze komen in de volgorde waarin je tikt.",
    add_photo: "Foto toevoegen", photo_name: "Naam", save_photo: "Foto opslaan", converting: "Omzetten…",
    photo_saved: "Foto opgeslagen", need_photo: "Kies minstens één foto", no_photos: "Nog geen opgeslagen foto's: voeg er een toe.",
    overwrite: "Er is al een plaatje met deze naam. Vervangen?",
    w_advanced: "Geavanceerd", w_advanced_d: "Elke actie met JSON-gegevens",
    name: "Naam", duration: "Seconden", entity: "Entiteit", icon: "Icoon", label: "Label", unit: "Eenheid",
    decimals: "Decimalen", color: "Kleur", condition: "Tonen", always: "Altijd", when: "Alleen als",
    is_on: "aan is", is_off: "uit is", value: "waarde", with_date: "Met datum", scroll: "Laten lopen",
    text: "Tekst", drawing: "Tekening", media: "Media-id of URL", action: "Actie", data: "Gegevens (JSON)",
    delete: "Verwijderen", cancel: "Annuleren", up: "Omhoog", down: "Omlaag",
    confirm_delete: "Dit scherm verwijderen?", bad_json: "De gegevens zijn geen geldige JSON", need_entity: "Kies eerst een entiteit",
    no_displays: "Nog geen panelen.", failed: "Mislukt", sent: "Verstuurd", canvas: "Canvas",
  },
};
PANEL_TEXTS.de = {
  ...PANEL_TEXTS.en,
  title: "LED-Panels", displays: "Anzeigen", draw: "Zeichnen", add: "Panel oder Gruppe hinzufügen",
  panel: "Panel", group: "Gruppe", on: "An", off: "Aus", back: "Zurück", save: "Speichern",
  carousel: "Karussell", resync: "Synchronisieren", wake: "Wecklicht", notifications: "Meldungen", layout: "Anordnung",
  red: "Rot", green: "Grün", fill: "Geht an", strength: "Farbstärke",
  fx_instant: "Sofort", fx_fade: "Langsam heller", fx_left_to_right: "Balken, links nach rechts",
  fx_right_to_left: "Balken, rechts nach links", fx_bottom_up: "Von unten nach oben", fx_center_out: "Kreis, von innen nach außen",
  fx_outside_in: "Von außen nach innen", fx_sunrise: "Sonnenaufgang", fx_sparkle: "Pixel für Pixel", w_album: "Fotoalbum", w_album_d: "Deine Fotos, jedes Mal ein anderes",
  add_photo: "Foto hinzufügen", save_photo: "Foto speichern", photo_name: "Name", style: "Stil",
  transition: "Übergang", theme: "Farbthema", use_theme: "Thema", own: "Eigene", as_carousel: "Wie das Karussell",
  role_text: "Text", role_icon: "Symbole", role_background: "Hintergrund", role_accent: "Akzent",
  tr_none: "Keiner", tr_random: "Jedes Mal anders", tr_flip: "Klappuhr", tr_dissolve: "Pixel für Pixel", tr_rain: "Einregnen",
  tr_push: "Zur Seite schieben", tr_slide_up: "Nach oben schieben", tr_wipe: "Ladebalken", tr_circle: "Kreis", tr_fade: "Überblenden",
  th_classic: "Klassisch", th_ocean: "Ozean", th_sunset: "Sonnenuntergang", th_forest: "Wald", th_night: "Nacht (gedimmt)", th_custom: "Eigene",
  auto: "Auto", delete: "Löschen", cancel: "Abbrechen",
  ramp: "Helligkeit aufbauen", ramp_hint: "An den Tagen des Wecklichts, unabhängig von den Farben.",
  ramp_start: "Ab", ramp_takes: "dauert", ramp_from_to: "Helligkeit", ramp_down: "Von hell nach dunkel",
  ramp_down_hint: "Umgekehrt, danach geht das Panel aus: ein Nachtlicht, das langsam ausgeht.",
  ramp_now: "jetzt",
  walkers: "Tiere", walkers_hint: "Ab und zu läuft ein Tier über das, was das Panel zeigt.",
  walk_between: "Zwischen", walk_every: "Alle", walk_to: "bis", walk_now: "Jetzt laufen lassen",
  walk_drawings: "Eigene Zeichnungen", walk_drawings_hint: "Leuchtende Pixel laufen mit; Schwarz ist durchsichtig.",
  walk_none: "Noch keine Zeichnungen.", walk_next: "nächstes etwa",
  walk_keep: "Bild dahinter stehen lassen", walk_keep_hint: "Aus: die übrigen LEDs gehen aus, solange ein Tier vorbeiläuft.",
  control: "Bedienung", settings: "Einstellungen", doing: "Was es tut", act_none: "Nichts geplant: es zeigt, was du sendest.",
  act_off: "Ausgeschaltet", act_screens: "Bildschirme", act_queued: "Meldungen warten", every_day: "jeden Tag",
  off_hint: "Aus. Einschalten, um die Einstellungen zu sehen.", by_hand: "von Hand", ramp_short: "Aufbau",
  tr_text: "Auch für gesendeten Text", tr_text_hint: "Text, den du unter Bedienung eingibst oder eine Automation sendet, kommt mit diesem Übergang. Meldungen immer.",
  style_hint2: "Wie das Panel von einem Bild zum nächsten wechselt, und welche Farben Bildschirme nutzen.",
  an_rabbit: "Hase", an_frog: "Frosch", an_bee: "Biene", an_duck: "Ente", an_horse: "Pferd",
};

function pt(hass, key) {
  const lang = ((hass && hass.language) || "en").slice(0, 2);
  return (PANEL_TEXTS[lang] || PANEL_TEXTS.en)[key] ?? PANEL_TEXTS.en[key] ?? key;
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[c]);
}

// --- widgets: friendly forms that become carousel screens -------------------

const WIDGETS = [
  { type: "sensor", icon: "mdi:gauge" },
  { type: "energy", icon: "mdi:flash" },
  { type: "weather", icon: "mdi:weather-partly-cloudy" },
  { type: "calendar", icon: "mdi:calendar-clock" },
  { type: "clock", icon: "mdi:clock-outline" },
  { type: "text", icon: "mdi:format-text" },
  { type: "album", icon: "mdi:image-multiple" },
  { type: "drawing", icon: "mdi:draw" },
  { type: "photo", icon: "mdi:image" },
  { type: "advanced", icon: "mdi:code-json" },
];

const TRANSITIONS = ["flip", "dissolve", "rain", "push", "slide_up", "wipe", "circle", "fade"];
const TRANSITION_CHOICES = ["none", "random", ...TRANSITIONS];
const THEME_ROLES = ["text", "icon", "background", "accent"];
// Ready-made colour themes: text, icons, background, accent.
const THEMES = {
  classic: ["#ffffff", "#ffc800", "#000000", "#ffffff"],
  ocean: ["#7fdfff", "#00a0ff", "#000814", "#00ffcc"],
  sunset: ["#ffb070", "#ff5040", "#140004", "#ffd000"],
  forest: ["#b0ff90", "#40c040", "#000a00", "#e0ff40"],
  neon: ["#ff40ff", "#00ffff", "#000000", "#ffff00"],
  candy: ["#ffc0e0", "#ff60a0", "#0a000a", "#80e0ff"],
  night: ["#a04040", "#802020", "#000000", "#c06030"],
};

/** A theme as set_carousel wants it: {name, text: [r,g,b], ...}. */
function themeFromColors(name, colors) {
  const theme = { name };
  THEME_ROLES.forEach((role, i) => { theme[role] = hexToRgb(colors[i]); });
  return theme;
}

const WEATHER_ICONS = {
  "clear-night": "mdi:weather-night", cloudy: "mdi:weather-cloudy", exceptional: "mdi:alert-circle-outline",
  fog: "mdi:weather-fog", hail: "mdi:weather-hail", lightning: "mdi:weather-lightning",
  "lightning-rainy": "mdi:weather-lightning-rainy", partlycloudy: "mdi:weather-partly-cloudy",
  pouring: "mdi:weather-pouring", rainy: "mdi:weather-rainy", snowy: "mdi:weather-snowy",
  "snowy-rainy": "mdi:weather-snowy-rainy", sunny: "mdi:weather-sunny", windy: "mdi:weather-windy",
  "windy-variant": "mdi:weather-windy-variant",
};

const DEVICE_CLASS_ICONS = {
  power: "mdi:flash", energy: "mdi:lightning-bolt", temperature: "mdi:thermometer",
  humidity: "mdi:water-percent", monetary: "mdi:currency-eur", battery: "mdi:battery",
  illuminance: "mdi:brightness-5", co2: "mdi:molecule-co2", gas: "mdi:fire", water: "mdi:water",
  pressure: "mdi:gauge", voltage: "mdi:sine-wave", current: "mdi:current-ac",
};

const SCREEN_ACTIONS = [
  "text", "send_layout", "send_text", "send_mdi_icon", "show_drawing", "send_photo",
  "show_gallery_image", "send_image_file", "send_image_data", "show_emoji", "show_slot",
  "show_preset", "set_scoreboard", "set_countdown", "set_stopwatch", "send_test_pattern",
];

/** A photo file, shrunk to at most `maxSide` px, as base64 JPEG. */
function shrinkImage(file, maxSide = 1024) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const k = Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight));
      const c = document.createElement("canvas");
      c.width = Math.max(1, Math.round(img.naturalWidth * k));
      c.height = Math.max(1, Math.round(img.naturalHeight * k));
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      resolve(c.toDataURL("image/jpeg", 0.9).split(",")[1]);
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("bad_photo")); };
    img.src = url;
  });
}

function hexToRgb(hex) {
  const v = parseInt(String(hex || "#ffffff").slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}

function rgbToHex(rgb) {
  return "#" + (rgb || [255, 255, 255]).map((c) => Number(c).toString(16).padStart(2, "0")).join("");
}

/** The Jinja expression (without braces) of a widget's condition, or "". */
function conditionExpr(cond) {
  if (!cond || !cond.entity || !cond.op) return "";
  const e = String(cond.entity).replace(/'/g, "");
  const v = String(cond.value ?? "").replace(/'/g, "");
  const num = Number.isFinite(parseFloat(v)) ? parseFloat(v) : 0;
  switch (cond.op) {
    case ">": return `states('${e}') | float(0) > ${num}`;
    case "<": return `states('${e}') | float(0) < ${num}`;
    case "=": return `states('${e}') == '${v}'`;
    case "!=": return `states('${e}') != '${v}'`;
    case "on": return `is_state('${e}', 'on')`;
    case "off": return `is_state('${e}', 'off')`;
    default: return "";
  }
}

/** The send_layout data of an icon with a text next to it, for the display's height. */
function iconTextLayout(size, iconName, text, color, extra = {}) {
  const height = size[1];
  const top = Math.max(0, Math.floor((height - 16) / 2));
  // One [r, g, b] for both, or the theme's roles: {icon, text, bg}.
  const c = Array.isArray(color) ? { icon: color, text: color } : color;
  const data = iconName
    ? { icon: iconName, icon_x: 0, icon_y: top, icon_size: 16, icon_color: c.icon, text, text_x: 18 }
    : { text, text_x: 0 };
  return { ...data, text_y: top + 4, text_color: c.text, ...(c.bg ? { bg_color: c.bg } : {}), ...extra };
}

/**
 * Turn a widget into a carousel screen: {name, action, data|text, duration,
 * show_if, widget}. `size` is the display's [width, height]. Pure, so it can
 * be tested; throws Error("need_entity") or Error("bad_json").
 */
function widgetToScreen(widget, size) {
  const w = { ...widget };
  const e = String(w.entity || "").replace(/'/g, "");
  // "theme": the carousel fills in its theme's colours when it shows the screen.
  const color = w.color === "theme"
    ? { icon: "@icon", text: "@text", bg: "@background" }
    : hexToRgb(w.color || "#ffffff");
  const decimals = Math.max(0, Math.min(3, parseInt(w.decimals ?? 0, 10) || 0));
  const conditions = [];
  let action = "send_layout";
  let data = {};
  let text;
  let rotate;

  const needEntity = () => { if (!e) throw new Error("need_entity"); };

  switch (w.type) {
    case "sensor":
    case "energy": {
      needEntity();
      const unit = w.unit ? ` ${w.unit}` : "";
      const label = w.label ? `${w.label} ` : "";
      const number = decimals ? `v | float(0) | round(${decimals})` : "v | float(0) | round(0) | int";
      const value = `{% set v = states('${e}') %}{{ (${number}) if v | is_number else v }}`;
      data = iconTextLayout(size, w.icon || "", `${label}${value}${unit}`, color);
      break;
    }
    case "weather": {
      needEntity();
      const icons = JSON.stringify(WEATHER_ICONS).replace(/"/g, "'");
      data = iconTextLayout(
        size,
        `{{ ${icons}.get(states('${e}'), 'mdi:weather-cloudy') }}`,
        `{{ state_attr('${e}', 'temperature') | float(0) | round(0) | int }}°`,
        color,
      );
      break;
    }
    case "calendar":
      needEntity();
      data = iconTextLayout(
        size, "mdi:calendar",
        `{{ state_attr('${e}', 'message') }} {{ as_timestamp(state_attr('${e}', 'start_time')) | timestamp_custom('%a %H:%M') }}`,
        color, { text_scroll: true },
      );
      conditions.push(`state_attr('${e}', 'message') is not none`);
      break;
    case "clock": {
      const format = w.with_date ? "%H:%M %d-%m" : "%H:%M";
      data = iconTextLayout(size, "mdi:clock-outline", `{{ now().strftime('${format}') }}`, color);
      break;
    }
    case "text":
      data = iconTextLayout(size, w.icon || "", String(w.text || ""), color,
        w.scroll ? { text_scroll: true } : {});
      break;
    case "album": {
      // One screen that shows the next photo each time it comes up.
      const photos = (w.photos || []).filter(Boolean);
      if (!photos.length) throw new Error("need_photo");
      action = "show_drawing";
      data = { name: photos[0] };
      rotate = photos.map((name) => ({ name }));
      break;
    }
    case "drawing":
      if (!w.drawing) throw new Error("need_entity");
      action = "show_drawing";
      data = { name: w.drawing };
      break;
    case "photo":
      if (!w.media) throw new Error("need_entity");
      action = "send_photo";
      data = /^https?:/.test(w.media) ? { url: w.media } : { media: w.media };
      if (w.focus_x != null && w.focus_y != null) {
        // The part chosen with the frame on the photo.
        Object.assign(data, { crop: "center", focus_x: Number(w.focus_x), focus_y: Number(w.focus_y), zoom: Number(w.zoom) || 1 });
      }
      break;
    case "advanced":
      action = w.action || "text";
      if (action === "text") text = String(w.text || "");
      else {
        try {
          data = w.data && String(w.data).trim() ? JSON.parse(w.data) : {};
        } catch (err) {
          throw new Error("bad_json");
        }
      }
      break;
    default:
      throw new Error(`unknown widget ${w.type}`);
  }

  const own = conditionExpr(w.cond);
  if (own) conditions.push(own);
  const screen = {
    name: String(w.name || "").trim() || w.type,
    action,
    duration: Math.max(2, parseFloat(w.duration) || 10),
    widget: w,
  };
  if (action === "text") screen.text = text;
  else screen.data = data;
  if (rotate) screen.rotate = rotate;
  if (w.transition) screen.transition = w.transition;
  if (conditions.length === 1) screen.show_if = `{{ ${conditions[0]} }}`;
  else if (conditions.length > 1) screen.show_if = `{{ ${conditions.map((c) => `(${c})`).join(" and ")} }}`;
  return screen;
}

/** A stored screen as a widget; one made by an action becomes "advanced". */
function screenToWidget(screen) {
  if (screen.widget) return { ...screen.widget, name: screen.name, duration: screen.duration };
  const isText = screen.action === "text";
  return {
    type: "advanced", name: screen.name, duration: screen.duration, action: screen.action,
    text: isText ? (screen.data?.value ?? screen.text ?? "") : "",
    data: isText ? "" : JSON.stringify(screen.data || {}, null, 2),
  };
}

/** Stored screens as set_carousel wants them back. */
function screensForService(screens) {
  return screens.map((s) => {
    const out = { name: s.name, action: s.action, duration: s.duration };
    if (s.action === "text") out.text = (s.data || {}).value ?? s.text ?? "";
    else out.data = s.data || {};
    if (s.show_if) out.show_if = s.show_if;
    if (s.rotate) out.rotate = s.rotate;
    if (s.transition) out.transition = s.transition;
    if (s.widget) out.widget = s.widget;
    return out;
  });
}

function moveItem(list, index, delta) {
  const target = index + delta;
  if (target < 0 || target >= list.length) return list.slice();
  const copy = list.slice();
  [copy[index], copy[target]] = [copy[target], copy[index]];
  return copy;
}

// --- wake light effects (same formula as wake_effects.py) --------------------

const WAKE_EFFECTS = [
  "instant", "fade", "left_to_right", "right_to_left", "bottom_up",
  "center_out", "outside_in", "sunrise", "sparkle",
];

function sparkleRank(x, y) {
  let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263)) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0;
  h = (h ^ (h >>> 16)) >>> 0;
  return (h % 10007) / 10007;
}

/** How lit pixel (x, y) is, 0..1, at progress 0..1. Pure. */
/** A fixed pseudo-random moment per column, 0..1 (transitions.py _column_start). */
function rainStart(x) {
  let v = Math.imul(x, 2654435761) >>> 0;
  v = (v ^ (v >>> 15)) >>> 0;
  v = Math.imul(v, 2246822519) >>> 0;
  v = (v ^ (v >>> 13)) >>> 0;
  return (v % 1000) / 1000;
}

/**
 * Colour of pixel (x, y) at moment t of a transition (0 = old, 1 = new):
 * a port of transitions.py `pixel`. `oldPx` / `newPx` are (x, y) => [r, g, b].
 */
function transitionPixel(effect, w, h, x, y, t, oldPx, newPx, accent) {
  if (t <= 0) return oldPx(x, y);
  if (t >= 1) return newPx(x, y);
  const dim = (c, k) => c.map((v) => Math.round(v * k));
  const clampY = (v) => Math.min(h - 1, Math.max(0, v));
  if (effect === "wipe" || effect === "circle" || effect === "dissolve") {
    const [fill, scale] = {
      wipe: ["left_to_right", w], circle: ["center_out", Math.hypot(w / 2, h / 2)], dissolve: ["sparkle", 40],
    }[effect];
    const k = wakeLevel(fill, w, h, x, y, t);
    if (k <= 0) return oldPx(x, y);
    if (k < 1 || wakeLevel(fill, w, h, x, y, t - 1.5 / scale) < 1) return accent;
    return newPx(x, y);
  }
  if (effect === "fade") return t < 0.5 ? dim(oldPx(x, y), 1 - 2 * t) : dim(newPx(x, y), 2 * t - 1);
  if (effect === "push") {
    const sx = x + Math.round(t * w);
    return sx < w ? oldPx(sx, y) : newPx(sx - w, y);
  }
  if (effect === "slide_up") {
    const top = Math.round((1 - t) * h);
    return y < top ? oldPx(x, y) : newPx(x, y - top);
  }
  if (effect === "rain") {
    const local = Math.min(1, Math.max(0, (t - rainStart(x) * 0.5) / 0.5));
    const sy = y + Math.round((1 - local) * h);
    return sy < h ? newPx(x, sy) : oldPx(x, y);
  }
  if (effect === "flip") {
    const mid = h / 2;
    if (t < 0.5) {
      const a = t * 2;
      if (y >= mid) return oldPx(x, y);
      if (y < mid - (1 - a) * mid) return newPx(x, y);
      return dim(oldPx(x, clampY(Math.floor(mid - (mid - y - 0.5) / Math.max(1 - a, 1e-6)))), 1 - 0.5 * a);
    }
    const b = (t - 0.5) * 2;
    if (y < mid) return newPx(x, y);
    if (y >= mid + b * mid) return oldPx(x, y);
    return dim(newPx(x, clampY(Math.floor(mid + (y + 0.5 - mid) / Math.max(b, 1e-6)))), 0.5 + 0.5 * b);
  }
  return newPx(x, y);
}

/** Two sample screens in a theme's colours, as ImageData of w x h. */
function sampleScreens(w, h, colors) {
  const draw = (label, iconShape) => {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    const g = c.getContext("2d");
    g.fillStyle = colors[2]; g.fillRect(0, 0, w, h);
    g.fillStyle = colors[1];
    const top = Math.max(0, Math.floor((h - 12) / 2));
    if (iconShape === "box") g.fillRect(2, top + 1, 9, 9);
    else { g.beginPath(); g.arc(6.5, top + 5.5, 5, 0, 7); g.fill(); }
    g.fillStyle = colors[0]; g.font = "bold 10px monospace"; g.textBaseline = "top";
    g.fillText(label, 15, top + 1);
    return g.getImageData(0, 0, w, h);
  };
  return [draw("12:34", "box"), draw("21°C", "sun")];
}

function wakeLevel(effect, width, height, x, y, progress) {
  const p = Math.min(1, Math.max(0, progress));
  if (effect === "instant") return 1;
  if (p <= 0) return 0;
  if (effect === "fade") return Math.max(0.03, p);
  const cx = x + 0.5;
  const cy = y + 0.5;
  let rank;
  let scale;
  if (effect === "left_to_right") { rank = cx / width; scale = width; }
  else if (effect === "right_to_left") { rank = (width - cx) / width; scale = width; }
  else if (effect === "bottom_up") { rank = (height - cy) / height; scale = height; }
  else if (effect === "center_out" || effect === "outside_in") {
    const reach = Math.hypot(width / 2, height / 2);
    const distance = Math.hypot(cx - width / 2, cy - height / 2) / reach;
    rank = effect === "center_out" ? distance : 1 - distance;
    scale = reach;
  } else if (effect === "sunrise") {
    const reach = Math.hypot(width / 2, height);
    rank = Math.hypot(cx - width / 2, cy - height) / reach;
    scale = reach;
  } else if (effect === "sparkle") { rank = sparkleRank(x, y); scale = 40; }
  else return 1;
  return Math.min(1, Math.max(0, p * (scale + 1) - rank * scale));
}

/** Text keys for the positions of a group's panels, per mode. */
function positionKeys(mode, count) {
  const ends = (first, last) => Array.from({ length: count }, (_, i) =>
    i === 0 ? first : i === count - 1 ? last : "pos_n");
  if (mode === "span_vertical") return ends("pos_top", "pos_bottom");
  if (mode === "span_horizontal") return ends("pos_left", "pos_right");
  if (mode === "span_grid") return ["pos_tl", "pos_tr", "pos_bl", "pos_br"].slice(0, count);
  return Array.from({ length: count }, () => "pos_n");
}

// --- the page ----------------------------------------------------------------

const STYLES = `
  :host { display: block; min-height: 100vh; background: var(--primary-background-color);
    color: var(--primary-text-color); font-family: var(--primary-font-family, Roboto, sans-serif);
    --lp-border: 1px solid var(--divider-color, rgba(127,127,127,.25));
    --lp-card: var(--ha-card-background, var(--card-background-color, #1c1c1c));
    --lp-soft: var(--secondary-background-color, rgba(127,127,127,.12));
    --lp-accent: var(--primary-color, #03a9f4); }
  * { box-sizing: border-box; }
  ha-icon { display: inline-flex; }
  .toolbar { position: sticky; top: 0; z-index: 4; display: flex; align-items: center; gap: 4px; height: 56px;
    padding: 0 8px; font-size: 20px; border-bottom: var(--lp-border);
    background: var(--app-header-background-color, var(--primary-background-color));
    color: var(--app-header-text-color, var(--primary-text-color)); }
  .toolbar .title { flex: 1; margin-left: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .icon-btn { width: 40px; height: 40px; border: none; border-radius: 50%; background: none; color: inherit;
    cursor: pointer; display: inline-flex; align-items: center; justify-content: center; font-size: 20px; text-decoration: none; }
  .icon-btn:hover { background: var(--lp-soft); }
  .tabs { position: sticky; top: 56px; z-index: 3; display: flex; padding: 0 16px; border-bottom: var(--lp-border);
    background: var(--primary-background-color); }
  .tab { padding: 12px 24px; border: none; background: none; color: var(--secondary-text-color); cursor: pointer;
    font: inherit; font-size: 14px; font-weight: 500; border-bottom: 2px solid transparent; }
  .tab:hover { color: var(--primary-text-color); }
  .tab.on { color: var(--lp-accent); border-bottom-color: var(--lp-accent); }
  .content { max-width: 1200px; margin: 0 auto; padding: 24px; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .chip { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 999px;
    border: var(--lp-border); background: var(--lp-card); font-size: 13px; color: var(--secondary-text-color); }
  .chip b { color: var(--primary-text-color); font-weight: 600; }
  .grid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(min(320px, 100%), 1fr)); }
  .card { background: var(--lp-card); border: var(--lp-border); border-radius: 12px; padding: 16px; }
  .display-card { cursor: pointer; display: flex; flex-direction: column; gap: 12px; transition: border-color .15s; }
  .display-card:hover { border-color: var(--lp-accent); }
  .head { display: flex; align-items: center; gap: 10px; }
  .head .name { font-size: 16px; font-weight: 500; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .status { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; color: var(--secondary-text-color); }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--disabled-text-color, #777); }
  .dot.on { background: var(--success-color, #43a047); }
  .muted { color: var(--secondary-text-color); font-size: 13px; }
  .pill { display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px; border-radius: 999px;
    background: var(--lp-soft); font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; }
  .add-card { display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 120px;
    border-style: dashed; color: var(--secondary-text-color); cursor: pointer; text-decoration: none; }
  .add-card:hover { color: var(--lp-accent); border-color: var(--lp-accent); }
  .seg { display: flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--lp-soft); flex-wrap: wrap; }
  .seg button { flex: 1; padding: 8px 6px; border: 1px solid transparent; border-radius: 8px; background: none;
    color: var(--secondary-text-color); font: inherit; font-size: 13px; font-weight: 500; cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 6px; white-space: nowrap;
    min-width: 0; overflow: hidden; text-overflow: ellipsis; }
  .seg button:hover:not(:disabled) { color: var(--primary-text-color); }
  .seg button:disabled { opacity: .4; cursor: default; }
  .seg button.on { background: color-mix(in srgb, var(--lp-accent) 18%, transparent);
    border-color: color-mix(in srgb, var(--lp-accent) 55%, transparent); color: var(--primary-text-color); }
  .dtabs { display: flex; gap: 4px; margin-bottom: 16px; border-bottom: var(--lp-border); overflow-x: auto; scrollbar-width: none; }
  .dtabs button { display: inline-flex; align-items: center; gap: 6px; padding: 10px 14px; border: none; background: none;
    color: var(--secondary-text-color); font: inherit; cursor: pointer; border-bottom: 2px solid transparent; white-space: nowrap; }
  .dtabs button:hover { color: var(--primary-text-color); }
  .dtabs button.on { color: var(--lp-accent); border-bottom-color: var(--lp-accent); }
  .dtabs .dot { width: 7px; height: 7px; }
  @media (max-width: 600px) {
    .dtabs { gap: 0; }
    .dtabs button { flex: 1 1 0; flex-direction: column; gap: 2px; padding: 8px 2px; font-size: 11px; position: relative; min-width: 0; }
    .dtabs button span:not(.dot) { overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
    .dtabs .dot { position: absolute; top: 6px; right: calc(50% - 16px); }
  }
  @media (max-width: 900px) { .wide-only { display: none; } }
  .acts { display: flex; flex-wrap: wrap; gap: 6px; margin: 2px 0 10px; min-height: 22px; align-items: center; }
  .act { display: inline-flex; align-items: center; gap: 4px; padding: 2px 8px; border-radius: 999px; font-size: 12px;
    background: color-mix(in srgb, var(--lp-accent) 14%, transparent); color: var(--primary-text-color); }
  .act b { font-weight: 600; }
  .act.dim { background: var(--secondary-background-color, rgba(127,127,127,.15)); color: var(--secondary-text-color); }
  .detail { display: grid; gap: 16px; grid-template-columns: minmax(300px, 420px) minmax(0, 1fr); align-items: start; }
  .col { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
  @media (max-width: 900px) { .detail { grid-template-columns: minmax(0, 1fr); } }
  .row.wrap { flex-wrap: wrap; }
  .row.wrap .txt { flex: 1 0 auto; }
  .row.wrap .days { margin-left: auto; flex-wrap: nowrap; }
  @media (max-width: 600px) { .content { padding: 12px; } .tab { flex: 1; padding: 12px 8px; }
    .seg button { font-size: 12px; padding: 8px 4px; gap: 4px; } .row.wrap .days button { width: 32px; } .row.wrap .days { gap: 3px; } }
  h3 { margin: 0; font-size: 16px; font-weight: 500; }
  .section-head { display: flex; align-items: center; gap: 8px; min-height: 32px; }
  .section-head h3 { flex: 1; }
  .hint { font-size: 12px; color: var(--secondary-text-color); margin: 2px 0 10px; }
  .row { display: flex; align-items: center; gap: 12px; padding: 10px 0; min-height: 52px; }
  .row + .row { border-top: var(--lp-border); }
  .row .ic { width: 36px; height: 36px; flex: none; border-radius: 50%; background: var(--lp-soft);
    display: inline-flex; align-items: center; justify-content: center; color: var(--lp-accent); font-weight: 600; font-size: 14px; }
  .row .txt { flex: 1; min-width: 0; }
  .t1 { font-size: 14px; }
  .t2 { font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .row.click { cursor: pointer; border-radius: 8px; margin: 0 -8px; padding: 10px 8px; }
  .row.click:hover { background: var(--lp-soft); }
  .chev { color: var(--secondary-text-color); display: inline-flex; }
  .switch { position: relative; width: 44px; height: 24px; flex: none; border: none; border-radius: 12px; cursor: pointer;
    background: var(--disabled-color, #666); transition: background .15s; padding: 0; }
  .switch::after { content: ""; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%;
    background: #fff; transition: left .15s; }
  .switch.on { background: var(--lp-accent); }
  .switch.on::after { left: 23px; }
  .switch:disabled { opacity: .4; cursor: default; }
  input[type=text], input[type=number], input[type=time], select, textarea { font: inherit; font-size: 14px;
    padding: 8px 10px; border-radius: 8px; border: var(--lp-border); background: var(--lp-soft); color: inherit; min-width: 0; }
  textarea { width: 100%; min-height: 110px; font-family: monospace; font-size: 12px; }
  input[type=range] { flex: 1; min-width: 80px; accent-color: var(--lp-accent); }
  input[type=color] { width: 40px; height: 34px; padding: 2px; border-radius: 8px; border: var(--lp-border); background: none; flex: none; }
  .btn { font: inherit; font-size: 14px; font-weight: 500; padding: 8px 14px; border-radius: 8px; cursor: pointer;
    border: var(--lp-border); background: none; color: var(--primary-text-color); display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
  .btn:hover { background: var(--lp-soft); }
  .btn.primary { background: var(--lp-accent); border-color: var(--lp-accent); color: var(--text-primary-color, #fff); }
  .btn.link { border: none; color: var(--lp-accent); padding: 6px 8px; }
  .btn:disabled { opacity: .45; cursor: default; }
  .grow { flex: 1; min-width: 0; }
  .days { display: flex; gap: 4px; flex-wrap: wrap; }
  .animals { display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0 10px; }
  .animal { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 6px; border-radius: 10px;
    border: var(--lp-border); background: none; color: inherit; font: inherit; font-size: 12px; cursor: pointer; opacity: .5; }
  .animal.on { opacity: 1; border-color: var(--lp-accent); }
  .animal canvas { width: 64px; height: 32px; image-rendering: pixelated; background: #000; border-radius: 4px; }
  .chip-btn { border: var(--lp-border); background: none; color: inherit; font: inherit; border-radius: 14px; padding: 4px 10px; cursor: pointer; }
  .chip-btn.on { background: var(--lp-accent); border-color: var(--lp-accent); color: var(--text-primary-color, #fff); }
  .days button { width: 36px; height: 32px; border-radius: 8px; border: var(--lp-border); background: none;
    color: var(--secondary-text-color); font: inherit; font-size: 12px; cursor: pointer; }
  .days button.on { background: var(--lp-accent); border-color: var(--lp-accent); color: var(--text-primary-color, #fff); }
  .mini { display: inline-flex; gap: 2px; }
  .mini button { width: 28px; height: 28px; border: none; border-radius: 6px; background: none; color: var(--secondary-text-color); cursor: pointer; font-size: 11px; }
  .mini button:hover { background: var(--lp-soft); color: var(--primary-text-color); }
  .wake-state { display: flex; align-items: center; gap: 10px; padding: 12px; border-radius: 10px; background: var(--lp-soft); margin-bottom: 10px; }
  .swatch { width: 14px; height: 14px; border-radius: 50%; border: var(--lp-border); flex: none; }
  .wake-state .swatch { width: 22px; height: 22px; }
  .row.sub { padding-top: 0; min-height: 40px; }
  .row.sub + .row, .row + .row.sub { border-top: none; }
  canvas.fx { width: 96px; height: 24px; flex: none; image-rendering: pixelated; border-radius: 4px; background: #000;
    border: var(--lp-border); }
  select.fx-pick { min-width: 150px; flex: 1 1 150px; }
  .fx-min { display: flex; align-items: center; gap: 8px; flex: none; margin-left: auto; }
  .strength { display: flex; align-items: center; gap: 8px; flex: 1 1 160px; margin-left: auto; }
  .backdrop { position: fixed; inset: 0; z-index: 10; background: rgba(0,0,0,.7); display: flex; align-items: center;
    justify-content: center; padding: 16px; }
  /* Themes often make cards see-through; the dialog gets the card colour
     painted over a solid base so it is always readable. */
  .dialog { width: min(560px, 100%); max-height: calc(100vh - 32px); overflow: auto;
    background-color: var(--primary-background-color, #111);
    background-image: linear-gradient(var(--lp-card), var(--lp-card)); box-shadow: 0 8px 32px rgba(0,0,0,.5);
    border: var(--lp-border); border-radius: 16px; padding: 20px; }
  .dialog h2 { margin: 0 0 16px; font-size: 18px; font-weight: 500; display: flex; align-items: center; gap: 10px; }
  .tiles { display: grid; gap: 8px; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
  .tile { display: flex; flex-direction: column; gap: 6px; padding: 12px; border-radius: 12px; border: var(--lp-border);
    background: none; color: inherit; font: inherit; text-align: left; cursor: pointer; }
  .tile:hover { border-color: var(--lp-accent); background: var(--lp-soft); }
  .tile .ic { color: var(--lp-accent); }
  .tile .t1 { font-weight: 500; }
  .field { display: flex; flex-direction: column; gap: 4px; margin-bottom: 12px; flex: 1; min-width: 0; }
  .field > label { font-size: 12px; color: var(--secondary-text-color); }
  .field-row { display: flex; gap: 10px; align-items: flex-end; flex-wrap: wrap; }
  .field-row > .field.narrow { flex: 0 0 100px; }
  .check { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; font-size: 14px; }
  .actions { display: flex; gap: 8px; align-items: center; margin-top: 12px; }
  canvas.tr { width: 128px; height: 32px; flex: none; image-rendering: pixelated; border-radius: 4px; background: #000; }
  .themes { display: grid; gap: 8px; grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); }
  .theme-tile { display: flex; flex-direction: column; gap: 6px; align-items: flex-start; padding: 8px 10px; border-radius: 10px;
    border: var(--lp-border); background: none; color: inherit; font: inherit; cursor: pointer; text-align: left; }
  .theme-tile.on { border-color: var(--lp-accent); background: var(--lp-soft); }
  .theme-tile.own { grid-column: 1 / -1; cursor: default; }
  .dots { display: flex; gap: 4px; }
  .dot-c { width: 14px; height: 14px; border-radius: 50%; border: 1px solid rgba(255,255,255,.25); }
  .own-colors { display: flex; flex-wrap: wrap; gap: 12px; }
  .own-colors label { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--secondary-text-color); }
  .own-colors input[type=color] { width: 32px; height: 28px; padding: 0; border: none; background: none; }
  .color-pick { display: flex; gap: 8px; align-items: center; }
  .color-pick .seg { flex: 1; }
  .album { display: grid; gap: 8px; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); }
  .thumb { position: relative; display: flex; flex-direction: column; gap: 4px; padding: 6px; border-radius: 10px;
    border: var(--lp-border); background: none; color: inherit; font: inherit; cursor: pointer; text-align: left; min-width: 0; }
  .thumb img { width: 100%; image-rendering: pixelated; background: #000; border-radius: 4px; }
  .thumb.on { border-color: var(--lp-accent); background: var(--lp-soft); }
  .thumb .n { position: absolute; top: 2px; right: 2px; min-width: 20px; height: 20px; border-radius: 10px;
    background: var(--lp-accent); color: #fff; font-size: 12px; display: flex; align-items: center; justify-content: center; }
  .thumb:not(.on) .n { display: none; }
  .thumb .cap { font-size: 12px; color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .newphoto { border: var(--lp-border); border-radius: 12px; padding: 12px; margin-bottom: 12px; }
  .toast { position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); z-index: 20; padding: 10px 16px;
    border-radius: 8px; background: var(--primary-text-color); color: var(--primary-background-color); font-size: 14px; }
  .empty { padding: 32px; text-align: center; color: var(--secondary-text-color); }
  .preview { min-height: 40px; }
  ha-entity-picker { display: block; }
`;

function icon(name, size = 20) {
  if (!name) return "";
  return `<ha-icon icon="${esc(name)}" style="--mdc-icon-size:${size}px"></ha-icon>`;
}

class BleLedPixelPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "displays";
    this._detail = null; // entry_id of the open display
    this._dtab = "now"; // tab within the open display
    this._drawTarget = null;
    this._overview = null;
    this._dialog = null;
    this._drawings = null;
    this._layoutDraft = null;
    this._priority = "normal";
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

  set panel(value) { this._panel = value; }

  connectedCallback() {
    this._timer = setInterval(() => this._load(true), 15000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    cancelAnimationFrame(this._fxFrame);
  }

  // --- data --------------------------------------------------------------------

  async _load(quiet = false) {
    if (!this._hass) return;
    if (quiet && (this._dialog || this._editing())) return;
    try {
      this._overview = await this._hass.callApi("GET", "ble_led_pixel/overview");
    } catch (err) {
      this._overview = { displays: [], error: err.message || String(err) };
    }
    if (this._detail && !this._display(this._detail)) this._detail = null;
    // A quiet refresh redraws only the overview cards' and wake light's state.
    if (!quiet || this._detail || this._tab === "displays") this._render();
  }

  _editing() {
    const el = this.shadowRoot.activeElement;
    return el && ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName) || this._tab === "draw";
  }

  async _loadDrawings() {
    try {
      this._drawings = (await this._hass.callApi("GET", "ble_led_pixel/drawings")).drawings || [];
    } catch (err) {
      this._drawings = [];
    }
  }

  _displays() { return this._overview?.displays || []; }
  _display(id) { return this._displays().find((d) => d.entry_id === id) || null; }
  _state(entityId) { return entityId ? this._hass.states[entityId] : undefined; }
  _isOn(entityId) { return this._state(entityId)?.state === "on"; }

  _size(d) {
    const attrs = this._state(d.entities.preview)?.attributes || {};
    const w = parseInt(attrs.width, 10);
    const h = parseInt(attrs.height, 10);
    return [w > 0 ? w : 64, h > 0 ? h : 16];
  }

  async _call(domain, service, data = {}, target) {
    try {
      await this._hass.callService(domain, service, data, target);
      return true;
    } catch (err) {
      this._toast(`${pt(this._hass, "failed")}: ${err.message || err}`);
      return false;
    }
  }

  _toast(text) {
    this.shadowRoot.querySelector(".toast")?.remove();
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = text;
    this.shadowRoot.append(el);
    setTimeout(() => el.remove(), 3000);
  }

  // --- rendering -----------------------------------------------------------------

  _render() {
    const h = this._hass;
    if (!h) return;
    const d = this._detail ? this._display(this._detail) : null;
    const scroll = window.scrollY;
    this.shadowRoot.innerHTML = `
      <style>${STYLES}</style>
      <div class="toolbar">
        ${d ? `<button class="icon-btn" data-action="back" title="${esc(pt(h, "back"))}">${icon("mdi:arrow-left", 22)}</button>`
            : `<ha-menu-button></ha-menu-button>`}
        <div class="title">${esc(d ? d.title : pt(h, "title"))}</div>
        <a class="icon-btn" href="/config/integrations/integration/ble_led_pixel" title="${esc(pt(h, "add"))}">${icon("mdi:plus", 22)}</a>
      </div>
      ${d ? "" : `<div class="tabs">
        ${["displays", "draw"].map((t) => `<button class="tab ${t === this._tab ? "on" : ""}" data-action="tab" data-tab="${t}">${esc(pt(h, t))}</button>`).join("")}
      </div>`}
      <div class="content">${this._overview?.error ? `<div class="card" style="margin-bottom:16px">${esc(this._overview.error)}</div>` : ""}<div class="body"></div></div>
      ${this._dialog ? `<div class="backdrop" data-action="close-backdrop"><div class="dialog">${this._dialogHtml()}</div></div>` : ""}`;

    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) { menu.hass = h; menu.narrow = this._narrow; }
    if (!this._wired) {
      this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
      this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
      this.shadowRoot.addEventListener("input", (ev) => this._onInput(ev));
      this._wired = true;
    }
    const body = this.shadowRoot.querySelector(".body");
    if (this._overview) {
      if (d) this._renderDetail(body, d);
      else if (this._tab === "draw") this._renderDraw(body);
      else this._renderList(body);
    }
    if (this._dialog) this._wireDialog();
    this._updateLive();
    this._animateEffects();
    window.scrollTo(0, scroll);
  }

  _kindPill(d) {
    const h = this._hass;
    return `<span class="pill">${esc(d.kind === "group" ? `${pt(h, "group")} · ${pt(h, d.mode || "mirror")}` : pt(h, "panel"))}</span>`;
  }

  _statusHtml(d) {
    const h = this._hass;
    if (!d.loaded) return `<span class="status"><span class="dot"></span>${esc(pt(h, "offline"))}</span>`;
    return `<span class="status" data-bind="status" data-entity="${esc(d.entities.power || "")}"></span>`;
  }

  _nowText(d) {
    const h = this._hass;
    const wake = d.wake_light;
    if (wake && wake.phase && wake.phase !== "off") return `${pt(h, "wake")}: ${pt(h, wake.phase)}`;
    const screen = this._state(d.entities.carousel_screen);
    if (screen && !["unknown", "unavailable", ""].includes(screen.state)) return `${pt(h, "now")}: ${screen.state}`;
    return pt(h, "nothing_yet");
  }

  _renderList(body) {
    const h = this._hass;
    const displays = this._displays();
    const panels = displays.filter((d) => d.kind === "panel").length;
    const groups = displays.length - panels;
    const running = displays.filter((d) => d.carousel?.enabled).length;
    const wakes = displays.filter((d) => d.wake_light?.enabled);
    body.innerHTML = `
      <div class="chips">
        <span class="chip">${icon("mdi:led-strip-variant", 16)} ${esc(pt(h, "panels"))} <b>${panels}</b></span>
        ${groups ? `<span class="chip">${icon("mdi:view-grid-outline", 16)} ${esc(pt(h, "groups"))} <b>${groups}</b></span>` : ""}
        ${running ? `<span class="chip">${icon("mdi:view-carousel", 16)} ${esc(pt(h, "carousel_running"))} <b>${running}</b></span>` : ""}
        ${wakes.map((d) => `<span class="chip">${icon("mdi:alarm", 16)} ${esc(pt(h, "wake_on"))} <b>${esc(d.wake_light.on_time)}</b> · ${esc(d.title)}</span>`).join("")}
      </div>
      <div class="grid">
        ${displays.map((d) => `
          <div class="card display-card" data-action="open" data-entry="${esc(d.entry_id)}">
            <div class="head">
              ${icon(d.kind === "group" ? "mdi:view-grid-outline" : "mdi:led-strip-variant", 22)}
              <span class="name">${esc(d.title)}</span>
              ${this._statusHtml(d)}
            </div>
            <div class="preview" data-preview="${esc(d.entities.preview || "")}"></div>
            <div class="head">${this._kindPill(d)}
              <span class="muted grow t2" data-bind="now" data-entry="${esc(d.entry_id)}"></span></div>
            ${this._activityHtml(d, true)}
            <div class="seg">
              <button data-action="toggle" data-entity="${esc(d.entities.power || "")}" data-bind="on">${icon("mdi:power", 16)} ${esc(pt(h, "power"))}</button>
              <button data-action="toggle" data-entity="${esc(d.entities.carousel || "")}" data-bind="on">${icon("mdi:view-carousel", 16)} ${esc(pt(h, "carousel"))}</button>
              <button data-action="press" data-entity="${esc(d.entities.carousel_next || "")}" data-bind="exists">${icon("mdi:skip-next", 16)} ${esc(pt(h, "next_screen"))}</button>
            </div>
          </div>`).join("")}
        <a class="card add-card" href="/config/integrations/integration/ble_led_pixel">${icon("mdi:plus", 20)} ${esc(pt(h, "add"))}</a>
      </div>
      ${displays.length ? "" : `<div class="empty">${esc(pt(h, "no_displays"))}</div>`}`;
    this._mountPreviews(body);
  }

  _mountPreviews(root) {
    root.querySelectorAll("[data-preview]").forEach((slot) => {
      const entity = slot.dataset.preview;
      if (!entity) return;
      customElements.whenDefined("ble-led-pixel-card").then(() => {
        if (!slot.isConnected) return;
        const el = document.createElement("ble-led-pixel-card");
        el.setConfig({ entity, frame_width: 0 });
        el.hass = this._hass;
        slot.append(el);
      });
    });
  }

  /** The tabs of an open display: only those it has. */
  _detailTabs(d) {
    const tabs = [{ key: "now", label: "control", icon: "mdi:gesture-tap" }];
    if (d.carousel) tabs.push({ key: "carousel", label: "carousel", icon: "mdi:view-carousel", on: d.carousel.enabled });
    if (d.wake_light) tabs.push({ key: "wake", label: "wake", icon: "mdi:alarm", on: d.wake_light.enabled || d.wake_light.ramp_enabled });
    if (d.walkers) tabs.push({ key: "walkers", label: "walkers", icon: "mdi:paw", on: d.walkers.enabled });
    tabs.push({ key: "settings", label: "settings", icon: "mdi:cog-outline" });
    return tabs;
  }

  _renderDetail(body, d) {
    const h = this._hass;
    const tabs = this._detailTabs(d);
    if (!tabs.some((t) => t.key === this._dtab)) this._dtab = "now";
    const content = {
      now: () => this._controlCardHtml(d) + this._notifyCardHtml(d),
      carousel: () => this._carouselCardHtml(d),
      wake: () => this._wakeCardHtml(d) + this._rampCardHtml(d),
      walkers: () => this._walkersCardHtml(d),
      settings: () => (d.kind === "group" ? this._layoutCardHtml(d) : this._rotationCardHtml(d)) + this._styleCardHtml(d),
    }[this._dtab]();
    body.innerHTML = `
      <div class="dtabs">${tabs.map((t) => `<button class="${t.key === this._dtab ? "on" : ""}" data-action="dtab" data-tab="${t.key}">
        ${icon(t.icon, 18)}<span>${esc(pt(h, t.label))}</span>${t.on ? `<span class="dot on"></span>` : ""}</button>`).join("")}</div>
      <div class="detail">
        <div class="col">
          <div class="card">
            <div class="head" style="margin-bottom:12px">${this._kindPill(d)}
              <span class="pill">${esc(pt(h, "canvas"))} ${this._size(d).join("×")}</span>
              <span class="grow"></span>${this._statusHtml(d)}</div>
            <div class="preview" data-preview="${esc(d.entities.preview || "")}"></div>
            <div class="muted" style="margin-top:10px" data-bind="now" data-entry="${esc(d.entry_id)}"></div>
          </div>
          <div class="card ${this._dtab === "now" ? "" : "wide-only"}">
            <div class="section-head"><h3>${esc(pt(h, "doing"))}</h3></div>
            ${this._activityHtml(d, false)}
          </div>
        </div>
        <div class="col">${content}</div>
      </div>`;
    this._mountPreviews(body);
  }

  _controlCardHtml(d) {
    const h = this._hass;
    return `<div class="card">
            <div class="section-head"><h3>${esc(pt(h, "control"))}</h3></div>
            <div class="row"><span class="ic">${icon("mdi:power")}</span><span class="txt t1">${esc(pt(h, "power"))}</span>
              <button class="switch" data-action="toggle" data-bind="on" data-entity="${esc(d.entities.power || "")}"></button></div>
            <div class="row"><span class="ic">${icon("mdi:brightness-6")}</span>
              <input type="range" min="1" max="100" data-bind="number" data-entity="${esc(d.entities.brightness || "")}" data-change="brightness">
              <span class="muted" style="width:32px;text-align:right" data-bind="number-label" data-entity="${esc(d.entities.brightness || "")}"></span></div>
            <div class="row"><span class="ic">${icon("mdi:format-text")}</span>
              <input type="text" class="grow" data-bind="text" data-entity="${esc(d.entities.display || "")}" placeholder="${esc(pt(h, "text_placeholder"))}">
              <button class="btn" data-action="show-text" data-entity="${esc(d.entities.display || "")}">${esc(pt(h, "show"))}</button></div>
            <div class="row click" data-action="open-draw" data-entry="${esc(d.entry_id)}"><span class="ic">${icon("mdi:draw")}</span>
              <span class="txt t1">${esc(pt(h, "open_editor"))}</span><span class="chev">${icon("mdi:chevron-right")}</span></div>
          </div>`;
  }

  _dayList(days) {
    const h = this._hass;
    if (days.length === 7) return pt(h, "every_day");
    return days.map((i) => new Date(2026, 11, 7 + i).toLocaleDateString(h.language || "en", { weekday: "short" }).replace(".", "").slice(0, 2)).join(" ");
  }

  _clock(iso) {
    return new Date(iso).toLocaleTimeString(this._hass.language || "en", { hour: "2-digit", minute: "2-digit" });
  }

  /** What a display does on its own: one line per thing that is switched on. */
  _activity(d) {
    const h = this._hass;
    const items = [];
    if (this._state(d.entities.power)?.state === "off") items.push({ icon: "mdi:power-off", tab: "now", label: "act_off", text: pt(h, "act_off"), dim: true });
    const c = d.carousel;
    if (c?.enabled) {
      items.push({ icon: "mdi:view-carousel", tab: "carousel", label: "carousel", short: `${c.screens.length}`,
        text: `${pt(h, "carousel")} · ${c.screens.length} ${pt(h, "act_screens")}${c.current ? ` · ${pt(h, "now")}: ${c.current}` : ""}` });
    }
    if (c?.queued) items.push({ icon: "mdi:message-alert-outline", tab: "now", label: "notifications", short: `${c.queued}`, text: `${c.queued} ${pt(h, "act_queued")}` });
    const w = d.wake_light;
    if (w?.enabled || (w && w.mode !== "auto")) {
      const phase = w.phase && w.phase !== "off" ? ` · ${pt(h, "now")} ${pt(h, w.phase)}${w.progress != null && w.progress < 1 ? ` ${Math.round(w.progress * 100)}%` : ""}` : "";
      const when = w.mode !== "auto" ? `${pt(h, "by_hand")}: ${pt(h, w.mode)}` : `${this._dayList(w.days)} · ${w.on_time}–${w.off_time}`;
      items.push({ icon: "mdi:alarm", tab: "wake", label: "wake", short: w.mode !== "auto" ? pt(h, w.mode) : w.on_time, text: `${pt(h, "wake")} · ${when}${phase}` });
    }
    if (w?.ramp_enabled) {
      const now = w.ramp_now != null ? ` · ${pt(h, "ramp_now")} ${w.ramp_now}%` : "";
      items.push({ icon: "mdi:brightness-auto", tab: "wake", label: "ramp_short", short: w.ramp_start,
        text: `${pt(h, "ramp")} · ${w.ramp_start}, ${w.ramp_minutes} ${pt(h, "minutes")} · ${w.ramp_from}% → ${w.ramp_to}%${now}` });
    }
    const k = d.walkers;
    if (k?.enabled) {
      const next = k.next_walk ? ` · ${pt(h, "walk_next")} ${this._clock(k.next_walk)}` : "";
      items.push({ icon: "mdi:paw", tab: "walkers", label: "walkers", short: `${k.start_time}–${k.end_time}`,
        text: `${pt(h, "walkers")} · ${this._dayList(k.days)} · ${k.start_time}–${k.end_time}${next}` });
    }
    return items;
  }

  _activityHtml(d, compact) {
    const h = this._hass;
    const items = this._activity(d);
    if (compact) {
      return `<div class="acts">${items.length ? items.map((it) => `<span class="act ${it.dim ? "dim" : ""}" title="${esc(it.text)}">${icon(it.icon, 14)}<b>${esc(pt(h, it.label))}</b>${it.short ? ` ${esc(it.short)}` : ""}</span>`).join("")
        : `<span class="muted t2">${esc(pt(h, "act_none"))}</span>`}</div>`;
    }
    if (!items.length) return `<div class="muted" style="padding:4px 0">${esc(pt(h, "act_none"))}</div>`;
    return items.map((it) => `<div class="row click" data-action="dtab" data-tab="${it.tab}"><span class="ic">${icon(it.icon)}</span>
      <span class="txt"><div class="t1" style="white-space:normal">${esc(it.text)}</div></span><span class="chev">${icon("mdi:chevron-right")}</span></div>`).join("");
  }

  _offHtml() {
    return `<div class="muted" style="padding:4px 0">${esc(pt(this._hass, "off_hint"))}</div>`;
  }

  _layoutCardHtml(d) {
    const h = this._hass;
    if (this._layoutDraft?.entry !== d.entry_id) {
      this._layoutDraft = { entry: d.entry_id, mode: d.mode || "mirror", members: (d.members || []).slice() };
    }
    const draft = this._layoutDraft;
    const titles = Object.fromEntries(this._displays().map((x) => [x.entry_id, x.title]));
    const keys = positionKeys(draft.mode, draft.members.length);
    const changed = draft.mode !== d.mode || draft.members.join() !== (d.members || []).join();
    const modes = {
      mirror: "mdi:content-copy", span_horizontal: "mdi:view-column-outline",
      span_vertical: "mdi:view-agenda-outline", span_grid: "mdi:view-grid-outline",
    };
    return `<div class="card">
      <div class="section-head"><h3>${esc(pt(h, "layout"))}</h3></div>
      <div class="hint">${esc(pt(h, "layout_hint"))}</div>
      <div class="seg">${Object.entries(modes).map(([m, ic]) => `<button class="${m === draft.mode ? "on" : ""}" data-action="layout-mode" data-mode="${m}" ${m === "span_grid" && draft.members.length !== 4 ? "disabled" : ""}>${icon(ic, 16)} ${esc(pt(h, m))}</button>`).join("")}</div>
      ${draft.mode === "mirror" ? "" : draft.members.map((m, i) => `
        <div class="row"><span class="ic">${i + 1}</span>
          <span class="txt"><div class="t1">${esc(titles[m] || m)}</div><div class="t2">${esc(pt(h, keys[i]))}${keys[i] === "pos_n" ? ` ${i + 1}` : ""}</div></span>
          <span class="mini"><button data-action="layout-move" data-index="${i}" data-delta="-1" title="${esc(pt(h, "up"))}">▲</button>
          <button data-action="layout-move" data-index="${i}" data-delta="1" title="${esc(pt(h, "down"))}">▼</button></span></div>`).join("")}
      <div class="actions"><span class="grow"></span><button class="btn primary" data-action="layout-save" ${changed ? "" : "disabled"}>${esc(pt(h, "save"))}</button></div>
      ${d.entities.resync ? `<div class="row" style="margin-top:8px;border-top:var(--lp-border)"><span class="ic">${icon("mdi:sync")}</span>
        <span class="txt"><div class="t1">${esc(pt(h, "resync"))}</div><div class="t2" style="white-space:normal">${esc(pt(h, "resync_hint"))}</div></span>
        <button class="btn" data-action="resync" data-entity="${esc(d.entities.resync)}">${icon("mdi:sync", 16)} ${esc(pt(h, "resync"))}</button></div>` : ""}
    </div>`;
  }

  _rotationCardHtml(d) {
    const h = this._hass;
    const st = this._state(d.entities.orientation);
    if (!st) return "";
    const options = st.attributes.options || ["0", "180"];
    return `<div class="card">
      <div class="section-head"><h3>${esc(pt(h, "rotation"))}</h3></div>
      <div class="hint">${esc(pt(h, "rotation_hint"))}</div>
      <div class="seg">${options.map((o) => `<button class="${o === st.state ? "on" : ""}" data-action="rotate" data-entity="${esc(d.entities.orientation)}" data-option="${esc(o)}">${icon("mdi:screen-rotation", 16)} ${esc(o)}${/^\d+$/.test(o) ? "°" : ""}</button>`).join("")}</div>
    </div>`;
  }

  _carouselCardHtml(d) {
    const h = this._hass;
    const screens = d.carousel?.screens || [];
    const widgetIcon = (s) => (WIDGETS.find((w) => w.type === s.widget?.type) || WIDGETS.at(-1)).icon;
    const subtitle = (s) => {
      const parts = [];
      if (s.widget?.entity) parts.push(this._state(s.widget.entity)?.attributes?.friendly_name || s.widget.entity);
      else if (s.widget?.type) parts.push(pt(h, `w_${s.widget.type}`));
      else parts.push(s.action);
      parts.push(`${s.duration} ${pt(h, "seconds")}`);
      if (s.widget?.cond?.entity) parts.push(`${pt(h, "only_if")} ${this._condText(s.widget.cond)}`);
      else if (s.show_if) parts.push(pt(h, "only_if") + " …");
      return parts.join(" · ");
    };
    return `<div class="card">
      <div class="section-head"><h3>${esc(pt(h, "carousel"))}</h3>
        <button class="btn link" data-action="press" data-bind="exists" data-entity="${esc(d.entities.carousel_next || "")}">${icon("mdi:skip-next", 18)} ${esc(pt(h, "next_screen"))}</button>
        <button class="switch" data-action="toggle" data-bind="on" data-entity="${esc(d.entities.carousel || "")}"></button></div>
      <div class="hint">${esc(pt(h, "carousel_hint"))}</div>
      ${!d.carousel?.enabled ? this._offHtml() : `
      ${screens.length ? screens.map((s, i) => `
        <div class="row click" data-action="edit-screen" data-index="${i}">
          <span class="ic">${icon(widgetIcon(s))}</span>
          <span class="txt"><div class="t1">${esc(s.name)}</div><div class="t2">${esc(subtitle(s))}</div></span>
          <span class="mini"><button data-action="move-screen" data-index="${i}" data-delta="-1" title="${esc(pt(h, "up"))}">▲</button>
          <button data-action="move-screen" data-index="${i}" data-delta="1" title="${esc(pt(h, "down"))}">▼</button></span>
          <span class="chev">${icon("mdi:chevron-right")}</span>
        </div>`).join("") : `<div class="muted" style="padding:8px 0">${esc(pt(h, "no_screens"))}</div>`}
      <div class="actions"><button class="btn" data-action="add-screen">${icon("mdi:plus", 18)} ${esc(pt(h, "add_screen"))}</button></div>`}
    </div>`;
  }

  /** The carousel's transition and colour theme. */
  _styleCardHtml(d) {
    const h = this._hass;
    if (!d.carousel) return "";
    const tr = d.carousel.transition || "none";
    const theme = d.carousel.theme || themeFromColors("classic", THEMES.classic);
    const colors = THEME_ROLES.map((role) => rgbToHex(theme[role]));
    const dots = (list) => list.map((c) => `<span class="dot-c" style="background:${esc(c)}"></span>`).join("");
    return `<div class="card">
      <div class="section-head"><h3>${esc(pt(h, "style"))}</h3></div>
      <div class="hint">${esc(pt(h, "style_hint2"))}</div>
      <div class="row sub wrap"><span class="ic">${icon("mdi:transition")}</span>
        <canvas class="tr" width="64" height="16" data-tr="${esc(tr)}" data-colors="${esc(colors.join(","))}"></canvas>
        <select class="grow fx-pick" data-change="style" data-key="transition">${TRANSITION_CHOICES.map((x) => `<option value="${x}" ${x === tr ? "selected" : ""}>${esc(pt(h, `tr_${x}`))}</option>`).join("")}</select>
      </div>
      ${tr === "none" ? "" : `<div class="row wrap"><span class="ic">${icon("mdi:format-text")}</span>
        <span class="txt" style="flex:1 1 180px;min-width:0"><div class="t1">${esc(pt(h, "tr_text"))}</div><div class="t2" style="white-space:normal">${esc(pt(h, "tr_text_hint"))}</div></span>
        <button class="switch ${d.carousel.transition_text ?? true ? "on" : ""}" data-action="tr-text"></button></div>`}
      <div class="field" style="margin-top:12px"><label>${esc(pt(h, "theme"))}</label>
        <div class="themes">${Object.entries(THEMES).map(([name, list]) => `
          <button class="theme-tile ${theme.name === name ? "on" : ""}" data-action="theme" data-theme="${name}">
            <span class="dots">${dots(list)}</span><span class="t2">${esc(pt(h, `th_${name}`))}</span></button>`).join("")}
          <div class="theme-tile own ${THEMES[theme.name] ? "" : "on"}"><span class="t2">${esc(pt(h, "th_custom"))}</span>
            <span class="own-colors">${THEME_ROLES.map((role, i) => `<label title="${esc(pt(h, `role_${role}`))}">
              <input type="color" data-change="theme-color" data-role="${role}" value="${esc(colors[i])}"><span>${esc(pt(h, `role_${role}`))}</span></label>`).join("")}</span>
          </div>
        </div>
        <div class="hint" style="margin-top:6px">${esc(pt(h, "theme_hint"))}</div>
      </div>
    </div>`;
  }

  async _style(d, change) {
    if (await this._call("ble_led_pixel", "set_carousel", change, { entity_id: d.entities.display })) await this._load();
  }

  _condText(cond) {
    const h = this._hass;
    const name = this._state(cond.entity)?.attributes?.friendly_name || cond.entity;
    if (cond.op === "on") return `${name} ${pt(h, "is_on")}`;
    if (cond.op === "off") return `${name} ${pt(h, "is_off")}`;
    return `${name} ${cond.op === "!=" ? "≠" : cond.op} ${cond.value}`;
  }

  _wakeCardHtml(d) {
    const h = this._hass;
    const w = d.wake_light;
    if (!w) return "";
    // 2026-12-07 is a Monday; the integration counts Monday as 0.
    const dayNames = [...Array(7)].map((_, i) =>
      new Date(2026, 11, 7 + i).toLocaleDateString(h.language || "en", { weekday: "short" }).replace(".", "").slice(0, 2));
    const phase = w.phase || "off";
    const phaseColor = phase === "off" ? "transparent" : rgbToHex(w[`${phase}_color`]);
    const off = !w.enabled;
    return `<div class="card">
      <div class="section-head"><h3>${esc(pt(h, "wake"))}</h3>
        <button class="switch ${w.enabled ? "on" : ""}" data-action="wake-enabled"></button></div>
      <div class="hint">${esc(pt(h, "wake_hint"))}</div>
      ${off ? this._offHtml() : `<div class="wake-state"><span class="swatch" style="background:${phaseColor}"></span>
        <span class="grow">${esc(pt(h, "now"))}: <b>${esc(pt(h, phase))}</b>${phase !== "off" && w.progress != null && w.progress < 1 ? ` <span class="muted">· ${Math.round(w.progress * 100)}%</span>` : ""}${w.mode !== "auto" ? ` <span class="muted">· ${esc(pt(h, "wake_by_hand"))}</span>` : ""}</span></div>
      <div class="seg">${["auto", "red", "green", "off"].map((m) => `<button class="${m === w.mode ? "on" : ""}" data-action="wake-mode" data-mode="${m}">${m === "red" || m === "green" ? `<span class="swatch" style="background:${rgbToHex(w[`${m}_color`])}"></span>` : icon(m === "auto" ? "mdi:calendar-clock" : "mdi:power-off", 16)} ${esc(pt(h, m))}</button>`).join("")}</div>
      <div>
      <div class="row wrap"><span class="ic">${icon("mdi:calendar-week")}</span><span class="txt t1">${esc(pt(h, "days"))}</span>
        <span class="days">${dayNames.map((n, i) => `<button class="${w.days.includes(i) ? "on" : ""}" data-action="wake-day" data-day="${i}">${esc(n)}</button>`).join("")}</span></div>
      <div class="row"><span class="ic">${icon("mdi:weather-night")}</span><span class="txt t1">${esc(pt(h, "red_from"))}</span>
        <input type="time" data-change="wake" data-key="on_time" value="${esc(w.on_time)}"><input type="color" data-change="wake" data-key="red_color" value="${rgbToHex(w.red_color)}"></div>
      ${this._effectRowHtml(w, "red")}
      <div class="row"><span class="ic">${icon("mdi:white-balance-sunny")}</span><span class="txt t1">${esc(pt(h, "green_from"))}</span>
        <input type="time" data-change="wake" data-key="green_time" value="${esc(w.green_time)}"><input type="color" data-change="wake" data-key="green_color" value="${rgbToHex(w.green_color)}"></div>
      ${this._effectRowHtml(w, "green")}
      <div class="row"><span class="ic">${icon("mdi:power-sleep")}</span><span class="txt t1">${esc(pt(h, "off_at"))}</span>
        <input type="time" data-change="wake" data-key="off_time" value="${esc(w.off_time)}"></div>
      <div class="row"><span class="ic">${icon("mdi:brightness-4")}</span><span class="t1">${esc(pt(h, "brightness"))}</span>
        <input type="range" min="1" max="100" value="${esc(w.brightness)}" data-change="wake" data-key="brightness" data-label="wake-brightness">
        <span class="muted" style="width:32px;text-align:right" data-label-of="wake-brightness">${esc(w.brightness)}</span></div>
      <div class="row wrap"><span class="ic">${icon("mdi:palette-outline")}</span>
        <span class="txt" style="flex:1 1 180px;min-width:0"><div class="t1">${esc(pt(h, "strength"))}</div><div class="t2" style="white-space:normal">${esc(pt(h, "strength_hint"))}</div></span>
        <span class="strength"><input type="range" min="1" max="100" value="${esc(w.strength ?? 100)}" data-change="wake" data-key="strength" data-label="wake-strength">
        <span class="muted" style="width:40px;text-align:right" data-label-of="wake-strength">${esc(w.strength ?? 100)}%</span></span></div>
      <div class="row"><span class="ic">${icon("mdi:power-off")}</span><span class="txt t1">${esc(pt(h, "turn_off_end"))}</span>
        <button class="switch ${w.turn_off ? "on" : ""}" data-action="wake-turn-off"></button></div>
      </div>`}
    </div>`;
  }

  /** The brightness ramp, on the wake light's days but switched on by itself. */
  _rampCardHtml(d) {
    const w = d.wake_light;
    if (!w) return "";
    return `<div class="card">${this._rampHtml(w)}</div>`;
  }

  /** The brightness ramp: from when, how long, from what to what, which way. */
  _rampHtml(w) {
    const h = this._hass;
    const on = !!w.ramp_enabled;
    const now = w.ramp_now != null ? ` <span class="muted">· ${esc(pt(h, "ramp_now"))} ${esc(w.ramp_now)}%</span>` : "";
    return `<div class="section-head"><h3>${esc(pt(h, "ramp"))}${now}</h3>
        <button class="switch ${on ? "on" : ""}" data-action="wake-ramp"></button></div>
      <div class="hint">${esc(pt(h, "ramp_hint"))}</div>
      ${on ? `<div class="row sub wrap"><span class="ic">${icon("mdi:clock-start")}</span>
        <span class="muted">${esc(pt(h, "ramp_start"))}</span>
        <input type="time" data-change="wake" data-key="ramp_start" value="${esc(w.ramp_start)}">
        <span class="muted">${esc(pt(h, "ramp_takes"))}</span>
        <input type="number" min="1" max="240" style="width:64px" data-change="wake" data-key="ramp_minutes" value="${esc(w.ramp_minutes)}">
        <span class="muted">${esc(pt(h, "minutes"))}</span></div>
      <div class="row sub wrap"><span class="ic">${icon("mdi:brightness-6")}</span>
        <span class="muted">${esc(pt(h, "ramp_from_to"))}</span>
        <input type="number" min="1" max="100" style="width:56px" data-change="wake" data-key="ramp_from" value="${esc(w.ramp_from)}">
        <span class="muted">% → </span>
        <input type="number" min="1" max="100" style="width:56px" data-change="wake" data-key="ramp_to" value="${esc(w.ramp_to)}">
        <span class="muted">%</span></div>
      <div class="row sub wrap"><span class="ic">${icon("mdi:weather-night")}</span>
        <span class="txt" style="flex:1 1 180px;min-width:0"><div class="t1">${esc(pt(h, "ramp_down"))}</div><div class="t2" style="white-space:normal">${esc(pt(h, "ramp_down_hint"))}</div></span>
        <button class="switch ${w.ramp_down ? "on" : ""}" data-action="wake-ramp-down"></button></div>` : ""}`;
  }

  /** Animals that now and then walk across the panel (panels only). */
  _walkersCardHtml(d) {
    const h = this._hass;
    const w = d.walkers;
    if (!w) return "";
    if (this._drawings === null || this._drawings === undefined) {
      this._drawings = [];
      this._loadDrawings().then(() => this._render());
    }
    const dayNames = [...Array(7)].map((_, i) =>
      new Date(2026, 11, 7 + i).toLocaleDateString(h.language || "en", { weekday: "short" }).replace(".", "").slice(0, 2));
    const sprites = this._overview?.animals?.sprites || {};
    const next = w.next_walk ? new Date(w.next_walk).toLocaleTimeString(h.language || "en", { hour: "2-digit", minute: "2-digit" }) : "";
    const drawings = this._drawings || [];
    const choices = [...Object.keys(sprites).map((a) => ({ value: a, label: pt(h, `an_${a}`) })),
      ...drawings.map((x) => ({ value: `drawing:${x.name}`, label: x.name }))];
    return `<div class="card">
      <div class="section-head"><h3>${esc(pt(h, "walkers"))}</h3>
        <button class="switch ${w.enabled ? "on" : ""}" data-action="walk-enabled"></button></div>
      <div class="hint">${esc(pt(h, "walkers_hint"))}${w.enabled && next ? ` <span class="muted">· ${esc(pt(h, "walk_next"))} ${esc(next)}</span>` : ""}</div>
      ${w.enabled ? `<div class="animals">${Object.keys(sprites).map((a) => `<button class="animal ${w.animals.includes(a) ? "on" : ""}" data-action="walk-animal" data-animal="${esc(a)}">
        <canvas class="walk" width="32" height="16" data-animal="${esc(a)}"></canvas><span>${esc(pt(h, `an_${a}`))}</span></button>`).join("")}</div>
      <div>
      <div class="row wrap"><span class="ic">${icon("mdi:calendar-week")}</span><span class="txt t1">${esc(pt(h, "days"))}</span>
        <span class="days">${dayNames.map((n, i) => `<button class="${w.days.includes(i) ? "on" : ""}" data-action="walk-day" data-day="${i}">${esc(n)}</button>`).join("")}</span></div>
      <div class="row wrap"><span class="ic">${icon("mdi:clock-outline")}</span><span class="txt t1">${esc(pt(h, "walk_between"))}</span>
        <input type="time" data-change="walk" data-key="start_time" value="${esc(w.start_time)}">
        <span class="muted">${esc(pt(h, "walk_to"))}</span>
        <input type="time" data-change="walk" data-key="end_time" value="${esc(w.end_time)}"></div>
      <div class="row wrap"><span class="ic">${icon("mdi:timer-sand")}</span><span class="txt t1">${esc(pt(h, "walk_every"))}</span>
        <input type="number" min="1" max="240" style="width:56px" data-change="walk" data-key="min_minutes" value="${esc(w.min_minutes)}">
        <span class="muted">${esc(pt(h, "walk_to"))}</span>
        <input type="number" min="1" max="240" style="width:56px" data-change="walk" data-key="max_minutes" value="${esc(w.max_minutes)}">
        <span class="muted">${esc(pt(h, "minutes"))}</span></div>
      <div class="row wrap"><span class="ic">${icon("mdi:image-filter-hdr")}</span>
        <span class="txt" style="flex:1 1 180px;min-width:0"><div class="t1">${esc(pt(h, "walk_keep"))}</div><div class="t2" style="white-space:normal">${esc(pt(h, "walk_keep_hint"))}</div></span>
        <button class="switch ${w.keep_background ? "on" : ""}" data-action="walk-keep"></button></div>
      <div class="row wrap"><span class="ic">${icon("mdi:draw")}</span>
        <span class="txt" style="flex:1 1 180px;min-width:0"><div class="t1">${esc(pt(h, "walk_drawings"))}</div><div class="t2" style="white-space:normal">${esc(pt(h, "walk_drawings_hint"))}</div></span></div>
      <div class="row sub wrap">${drawings.length ? drawings.map((x) => `<button class="chip-btn ${w.drawings.includes(x.name) ? "on" : ""}" data-action="walk-drawing" data-name="${esc(x.name)}">${esc(x.name)}</button>`).join("") : `<span class="muted">${esc(pt(h, "walk_none"))}</span>`}</div>
      </div>` : this._offHtml()}
      <div class="row"><select class="grow" data-walk-pick>${choices.map((c) => `<option value="${esc(c.value)}">${esc(c.label)}</option>`).join("")}</select>
        <button class="btn primary" data-action="walk-now">${icon("mdi:paw", 16)} ${esc(pt(h, "walk_now"))}</button></div>
    </div>`;
  }

  /** How a colour comes on: effect, minutes, and a little moving preview. */
  _effectRowHtml(w, phase) {
    const h = this._hass;
    const effect = w[`${phase}_effect`] || "instant";
    return `<div class="row sub wrap">
      <span class="ic">${icon(phase === "red" ? "mdi:progress-clock" : "mdi:progress-check")}</span>
      <canvas class="fx" width="64" height="16" data-fx="${esc(effect)}" data-color="${rgbToHex(w[`${phase}_color`])}" data-strength="${esc(w.strength ?? 100)}"></canvas>
      <select class="grow fx-pick" data-change="wake" data-key="${phase}_effect">${WAKE_EFFECTS.map((e) => `<option value="${e}" ${e === effect ? "selected" : ""}>${esc(pt(h, `fx_${e}`))}</option>`).join("")}</select>
      ${effect === "instant" ? "" : `<span class="fx-min"><span class="muted">${esc(pt(h, "fill_in"))}</span>
      <input type="number" min="0" max="120" step="0.5" style="width:64px" data-change="wake" data-key="${phase}_minutes" value="${esc(w[`${phase}_minutes`] ?? 0)}">
      <span class="muted">${esc(pt(h, "minutes"))}</span></span>`}
    </div>`;
  }

  /** Play the effect previews: a few seconds filling, a moment full, again. */
  _animateEffects() {
    cancelAnimationFrame(this._fxFrame);
    const canvases = [...this.shadowRoot.querySelectorAll("canvas.fx")];
    const previews = [...this.shadowRoot.querySelectorAll("canvas.tr")];
    const animals = [...this.shadowRoot.querySelectorAll("canvas.walk")];
    if (!canvases.length && !previews.length && !animals.length) return;
    const start = performance.now();
    const tick = (now) => {
      for (const c of previews) if (c.isConnected) this._drawTransition(c, (now - start) / 1000);
      for (const c of animals) if (c.isConnected) this._drawAnimal(c, (now - start) / 1000);
      const t = ((now - start) / 1000) % 4;
      const progress = Math.min(1, t / 3);
      for (const c of canvases) {
        if (!c.isConnected) continue;
        const ctx = c.getContext("2d");
        const img = ctx.createImageData(c.width, c.height);
        const [r, g, b] = hexToRgb(c.dataset.color);
        const k = Math.max(0.25, Number(c.dataset.strength) / 100); // stay visible on screen
        for (let y = 0; y < c.height; y++) {
          for (let x = 0; x < c.width; x++) {
            const v = wakeLevel(c.dataset.fx, c.width, c.height, x, y, progress) * k;
            const i = (y * c.width + x) * 4;
            img.data[i] = r * v; img.data[i + 1] = g * v; img.data[i + 2] = b * v; img.data[i + 3] = 255;
          }
        }
        ctx.putImageData(img, 0, 0);
      }
      if ([...canvases, ...previews, ...animals].some((c) => c.isConnected)) this._fxFrame = requestAnimationFrame(tick);
    };
    this._fxFrame = requestAnimationFrame(tick);
  }

  /** An animal's walking frames, swapping like on the panel (walkers.py). */
  _drawAnimal(c, seconds) {
    const { sprites = {}, palette = {} } = this._overview?.animals || {};
    const frames = sprites[c.dataset.animal];
    if (!frames) return;
    // The first tick can come a hair before `start`: never a negative frame.
    const rows = frames[Math.max(0, Math.floor(seconds / 0.14)) % frames.length];
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#000"; ctx.fillRect(0, 0, c.width, c.height);
    const x0 = Math.floor((c.width - rows[0].length) / 2), y0 = Math.floor((c.height - rows.length) / 2);
    rows.forEach((row, y) => [...row].forEach((ch, x) => {
      const rgb = palette[ch];
      if (!rgb) return;
      ctx.fillStyle = `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`;
      ctx.fillRect(x0 + x, y0 + y, 1, 1);
    }));
  }

  /** One moment of the transition preview: 12:34 -> 21°C and back, every 2.5 s. */
  _drawTransition(c, seconds) {
    const w = c.width, h = c.height;
    const colors = c.dataset.colors.split(",");
    if (!c._samples || c._samplesFor !== c.dataset.colors) {
      c._samples = sampleScreens(w, h, colors);
      c._samplesFor = c.dataset.colors;
    }
    const pass = Math.floor(seconds / 2.5);
    const within = seconds % 2.5;
    const t = Math.min(1, within / 1.0);
    let effect = c.dataset.tr;
    if (effect === "random") effect = TRANSITIONS[pass % TRANSITIONS.length];
    const [from, to] = pass % 2 ? [c._samples[1], c._samples[0]] : c._samples;
    const get = (img) => (x, y) => { const i = (y * w + x) * 4; return [img.data[i], img.data[i + 1], img.data[i + 2]]; };
    const ctx = c.getContext("2d");
    const out = ctx.createImageData(w, h);
    const accent = hexToRgb(colors[3]);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const px = effect === "none" ? (t < 0.5 ? get(from)(x, y) : get(to)(x, y))
          : transitionPixel(effect, w, h, x, y, t, get(from), get(to), accent);
        const i = (y * w + x) * 4;
        out.data[i] = px[0]; out.data[i + 1] = px[1]; out.data[i + 2] = px[2]; out.data[i + 3] = 255;
      }
    }
    ctx.putImageData(out, 0, 0);
  }

  _notifyCardHtml(d) {
    const h = this._hass;
    return `<div class="card">
      <div class="section-head"><h3>${esc(pt(h, "notifications"))}</h3>
        <button class="btn link" data-action="dismiss">${esc(pt(h, "dismiss_all"))}</button></div>
      <div class="row"><input type="text" class="grow" data-notify="text" placeholder="${esc(pt(h, "notify_placeholder"))}">
        <button class="btn primary" data-action="notify">${icon("mdi:send", 16)} ${esc(pt(h, "send"))}</button></div>
      <div class="seg">${["low", "normal", "high", "critical"].map((p) => `<button class="${p === this._priority ? "on" : ""}" data-action="priority" data-priority="${p}">${esc(pt(h, p))}</button>`).join("")}</div>
    </div>`;
  }

  _renderDraw(body) {
    const h = this._hass;
    const displays = this._displays();
    if (!displays.length) { body.innerHTML = `<div class="empty">${esc(pt(h, "no_displays"))}</div>`; return; }
    if (!this._display(this._drawTarget)) this._drawTarget = displays[0].entry_id;
    const d = this._display(this._drawTarget);
    body.innerHTML = `
      <div class="seg" style="margin-bottom:16px">${displays.map((x) => `<button class="${x.entry_id === d.entry_id ? "on" : ""}" data-action="draw-target" data-entry="${esc(x.entry_id)}">${icon(x.kind === "group" ? "mdi:view-grid-outline" : "mdi:led-strip-variant", 16)} ${esc(x.title)}</button>`).join("")}</div>
      <div class="editor"></div>`;
    customElements.whenDefined("ble-led-pixel-editor-card").then(() => {
      const slot = body.querySelector(".editor");
      if (!slot) return;
      const el = document.createElement("ble-led-pixel-editor-card");
      el.setConfig({ entity: d.entities.display });
      el.hass = this._hass;
      slot.append(el);
    });
  }

  /** Switches, sliders, texts and status, without rebuilding the page. */
  _updateLive() {
    const root = this.shadowRoot;
    const h = this._hass;
    root.querySelectorAll("ble-led-pixel-card, ble-led-pixel-editor-card, ha-menu-button, ha-entity-picker")
      .forEach((el) => { el.hass = h; });
    root.querySelectorAll("[data-bind]").forEach((el) => {
      const st = this._state(el.dataset.entity);
      switch (el.dataset.bind) {
        case "on": el.classList.toggle("on", st?.state === "on"); el.disabled = !st; break;
        case "exists": el.disabled = !st; break;
        case "number":
          if (st && root.activeElement !== el) el.value = parseFloat(st.state) || 1;
          el.disabled = !st; break;
        case "number-label": el.textContent = st ? Math.round(parseFloat(st.state) || 0) : ""; break;
        case "text":
          if (st && root.activeElement !== el && !el.dataset.touched) {
            el.value = ["unknown", "unavailable"].includes(st.state) ? "" : st.state;
          }
          break;
        case "status": {
          const on = st?.state === "on";
          el.innerHTML = `<span class="dot ${on ? "on" : ""}"></span>${esc(pt(h, on ? "on" : "off"))}`;
          break;
        }
        case "now": {
          const d = this._display(el.dataset.entry);
          if (d) el.textContent = this._nowText(d);
          break;
        }
        default: break;
      }
    });
  }

  // --- events --------------------------------------------------------------------

  _onInput(ev) {
    const el = ev.target;
    if (el.dataset.bind === "text") el.dataset.touched = "1";
    if (el.dataset.label) {
      const label = this.shadowRoot.querySelector(`[data-label-of="${el.dataset.label}"]`);
      if (label) label.textContent = el.dataset.label === "wake-strength" ? `${el.value}%` : el.value;
    }
    if (el.dataset.bind === "number") {
      const label = this.shadowRoot.querySelector(`[data-bind="number-label"][data-entity="${el.dataset.entity}"]`);
      if (label) label.textContent = el.value;
    }
  }

  async _onClick(ev) {
    const target = ev.target.closest("[data-action]");
    if (!target || target.disabled) return;
    const a = target.dataset.action;
    const d = this._detail ? this._display(this._detail) : null;
    switch (a) {
      case "tab": this._tab = target.dataset.tab; this._render(); break;
      case "open":
        this._detail = target.dataset.entry; this._dtab = "now"; this._layoutDraft = null; this._render(); window.scrollTo(0, 0); break;
      case "dtab": this._dtab = target.dataset.tab; this._render(); break;
      case "tr-text": await this._style(d, { transition_text: !(d.carousel?.transition_text ?? true) }); break;
      case "back": this._detail = null; this._render(); break;
      case "open-draw": this._detail = null; this._tab = "draw"; this._drawTarget = target.dataset.entry; this._render(); break;
      case "draw-target": this._drawTarget = target.dataset.entry; this._render(); break;
      case "toggle": {
        const entity = target.dataset.entity;
        if (entity) await this._call(entity.split(".")[0], this._isOn(entity) ? "turn_off" : "turn_on", {}, { entity_id: entity });
        break;
      }
      case "press": if (target.dataset.entity) await this._call("button", "press", {}, { entity_id: target.dataset.entity }); break;
      case "resync":
        if (await this._call("button", "press", {}, { entity_id: target.dataset.entity })) this._toast(pt(this._hass, "resynced"));
        break;
      case "show-text": {
        const input = this.shadowRoot.querySelector('input[data-bind="text"]');
        if (await this._call("text", "set_value", { value: input.value }, { entity_id: target.dataset.entity })) {
          delete input.dataset.touched;
          this._toast(pt(this._hass, "sent"));
        }
        break;
      }
      case "rotate":
        await this._call("select", "select_option", { option: target.dataset.option }, { entity_id: target.dataset.entity });
        setTimeout(() => this._render(), 400);
        break;
      case "layout-mode": this._layoutDraft.mode = target.dataset.mode; this._render(); break;
      case "layout-move":
        this._layoutDraft.members = moveItem(this._layoutDraft.members, Number(target.dataset.index), Number(target.dataset.delta));
        this._render(); break;
      case "layout-save": await this._saveLayout(d); break;
      case "add-screen": this._dialog = { kind: "pick" }; this._render(); break;
      case "pick-widget": {
        const type = target.dataset.type;
        const widget = { type, name: pt(this._hass, `w_${type}`), duration: 10, color: "theme" };
        if (type === "energy") widget.icon = "mdi:flash";
        if (type === "album") widget.photos = [];
        if (type === "drawing" || type === "album") await this._loadDrawings();
        this._dialog = { kind: "edit", index: -1, widget, size: this._size(d) };
        this._render(); break;
      }
      case "edit-screen": {
        const index = Number(target.dataset.index);
        const widget = screenToWidget(d.carousel.screens[index]);
        if (widget.type === "drawing" || widget.type === "album") await this._loadDrawings();
        this._dialog = { kind: "edit", index, widget, size: this._size(d) };
        this._render(); break;
      }
      case "move-screen":
        await this._saveScreens(d, moveItem(screensForService(d.carousel.screens), Number(target.dataset.index), Number(target.dataset.delta)));
        break;
      case "close-backdrop": if (ev.target === target) { this._dialog = null; this._render(); } break;
      case "dialog-cancel": this._dialog = null; this._render(); break;
      case "dialog-save": await this._saveWidget(d); break;
      case "color-mode": {
        this._collectDialog();
        const w = this._dialog.widget;
        if (target.dataset.mode === "theme") { if (w.color !== "theme") w.ownColor = w.color; w.color = "theme"; }
        else w.color = w.ownColor || "#ffffff";
        this._render(); break;
      }
      case "theme": {
        const name = target.dataset.theme;
        await this._style(d, { theme: themeFromColors(name, THEMES[name]) }); break;
      }
      case "album-add": this.shadowRoot.querySelector(".dialog .album-file")?.click(); break;
      case "album-toggle": {
        this._collectDialog();
        const w = this._dialog.widget;
        const name = target.dataset.name;
        const photos = w.photos || [];
        w.photos = photos.includes(name) ? photos.filter((x) => x !== name) : [...photos, name];
        this._render(); break;
      }
      case "album-cancel-photo": this._collectDialog(); this._dialog.newPhoto = null; this._render(); break;
      case "album-save-photo": await this._saveAlbumPhoto(); break;
      case "dialog-delete": {
        if (!confirm(pt(this._hass, "confirm_delete"))) return;
        const index = this._dialog.index;
        this._dialog = null;
        await this._saveScreens(d, screensForService(d.carousel.screens).filter((_, i) => i !== index));
        break;
      }
      case "cond-mode":
        this._collectDialog();
        this._dialog.widget.cond = target.dataset.mode === "when" ? { entity: "", op: ">", value: "" } : null;
        this._render(); break;
      case "wake-enabled": await this._wake(d, { enabled: !d.wake_light.enabled }); break;
      case "wake-turn-off": await this._wake(d, { turn_off: !d.wake_light.turn_off }); break;
      case "wake-ramp": await this._wake(d, { ramp_enabled: !d.wake_light.ramp_enabled }); break;
      case "wake-ramp-down": await this._wake(d, { ramp_down: !d.wake_light.ramp_down }); break;
      case "walk-enabled": await this._walkers(d, { enabled: !d.walkers.enabled }); break;
      case "walk-keep": await this._walkers(d, { keep_background: !d.walkers.keep_background }); break;
      case "walk-day": {
        const day = Number(target.dataset.day);
        const days = d.walkers.days.includes(day) ? d.walkers.days.filter((x) => x !== day) : [...d.walkers.days, day];
        await this._walkers(d, { days: days.sort() }); break;
      }
      case "walk-animal": {
        const a = target.dataset.animal;
        const list = d.walkers.animals.includes(a) ? d.walkers.animals.filter((x) => x !== a) : [...d.walkers.animals, a];
        await this._walkers(d, { animals: list }); break;
      }
      case "walk-drawing": {
        const n = target.dataset.name;
        const list = d.walkers.drawings.includes(n) ? d.walkers.drawings.filter((x) => x !== n) : [...d.walkers.drawings, n];
        await this._walkers(d, { drawings: list }); break;
      }
      case "walk-now": {
        const pick = this.shadowRoot.querySelector("[data-walk-pick]")?.value || "";
        const data = pick.startsWith("drawing:") ? { drawing: pick.slice(8) } : (pick ? { animal: pick } : {});
        await this._call("ble_led_pixel", "show_walker", data, { entity_id: d.entities.display });
        break;
      }
      case "wake-mode": await this._wake(d, { mode: target.dataset.mode }); break;
      case "wake-day": {
        const day = Number(target.dataset.day);
        const days = d.wake_light.days.includes(day)
          ? d.wake_light.days.filter((x) => x !== day) : [...d.wake_light.days, day];
        await this._wake(d, { days: days.sort() }); break;
      }
      case "priority":
        this._priority = target.dataset.priority;
        target.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b === target));
        break;
      case "notify": {
        const input = this.shadowRoot.querySelector('[data-notify="text"]');
        if (!input.value.trim()) return;
        if (await this._call("ble_led_pixel", "show_notification",
          { name: "panel", text: input.value, priority: this._priority }, { entity_id: d.entities.display })) {
          input.value = "";
          this._toast(pt(this._hass, "sent"));
        }
        break;
      }
      case "dismiss": await this._call("ble_led_pixel", "dismiss_notification", {}, { entity_id: d.entities.display }); break;
      default: break;
    }
  }

  async _onChange(ev) {
    const el = ev.target;
    const d = this._detail ? this._display(this._detail) : null;
    if (el.dataset.change === "brightness" && el.dataset.entity) {
      await this._call("number", "set_value", { value: Number(el.value) }, { entity_id: el.dataset.entity });
    } else if (el.dataset.change === "style" && d) {
      await this._style(d, { [el.dataset.key]: el.value });
    } else if (el.dataset.change === "theme-color" && d) {
      const current = d.carousel?.theme || themeFromColors("classic", THEMES.classic);
      await this._style(d, { theme: { ...current, name: "custom", [el.dataset.role]: hexToRgb(el.value) } });
    } else if (el.dataset.change === "walk" && d) {
      const key = el.dataset.key;
      const value = key.endsWith("_minutes") ? Number(el.value) : el.value;
      await this._walkers(d, { [key]: value });
    } else if (el.dataset.change === "wake" && d) {
      const key = el.dataset.key;
      let value = el.value;
      if (key.endsWith("_color")) value = hexToRgb(value);
      if (["brightness", "strength", "red_minutes", "green_minutes", "ramp_minutes", "ramp_from", "ramp_to"].includes(key)) value = Number(value);
      const change = { [key]: value };
      // An effect needs time to fill: give it some when it had none.
      const phase = key.replace("_effect", "");
      if (key.endsWith("_effect") && value !== "instant" && !Number(d.wake_light?.[`${phase}_minutes`])) {
        change[`${phase}_minutes`] = phase === "red" ? 10 : 2;
      }
      await this._wake(d, change);
    } else if (el.dataset.rerender) {
      this._collectDialog();
      this._render();
    }
  }

  async _walkers(d, data) {
    if (await this._call("ble_led_pixel", "set_walkers", data, { entity_id: d.entities.display })) await this._load();
  }

  async _wake(d, data) {
    if (await this._call("ble_led_pixel", "set_wake_light", data, { entity_id: d.entities.display })) await this._load();
  }

  async _saveLayout(d) {
    try {
      await this._hass.callApi("POST", "ble_led_pixel/group_layout", {
        entry_id: d.entry_id, mode: this._layoutDraft.mode, members: this._layoutDraft.members,
      });
      this._toast(pt(this._hass, "saved"));
      setTimeout(() => { this._layoutDraft = null; this._load(); }, 1500);
    } catch (err) {
      this._toast(`${pt(this._hass, "failed")}: ${err.body?.message || err.message || err}`);
    }
  }

  async _saveScreens(d, screens) {
    if (await this._call("ble_led_pixel", "set_carousel", { screens }, { entity_id: d.entities.display })) {
      await this._load();
    } else {
      this._render();
    }
  }

  async _saveWidget(d) {
    this._collectDialog();
    let screen;
    try {
      screen = widgetToScreen(this._dialog.widget, this._size(d));
    } catch (err) {
      this._toast(pt(this._hass, ["bad_json", "need_photo"].includes(err.message) ? err.message : "need_entity"));
      return;
    }
    const screens = screensForService(d.carousel?.screens || []);
    if (this._dialog.index >= 0) screens[this._dialog.index] = screen;
    else screens.push(screen);
    this._dialog = null;
    await this._saveScreens(d, screens);
  }

  // --- the screen dialog ---------------------------------------------------------

  _dialogHtml() {
    const h = this._hass;
    if (this._dialog.kind === "pick") {
      return `<h2>${esc(pt(h, "choose_widget"))}</h2>
        <div class="tiles">${WIDGETS.map((w) => `
          <button class="tile" data-action="pick-widget" data-type="${w.type}">
            <span class="ic">${icon(w.icon, 26)}</span>
            <span class="t1">${esc(pt(h, `w_${w.type}`))}</span>
            <span class="t2" style="white-space:normal">${esc(pt(h, `w_${w.type}_d`))}</span>
          </button>`).join("")}</div>
        <div class="actions"><span class="grow"></span><button class="btn" data-action="dialog-cancel">${esc(pt(h, "cancel"))}</button></div>`;
    }
    const w = this._dialog.widget;
    const f = (label, inner, cls = "") => `<div class="field ${cls}"><label>${esc(pt(h, label))}</label>${inner}</div>`;
    const picker = (key, domains, classes) =>
      `<div data-picker="${key}" data-domains="${esc((domains || []).join(","))}" data-classes="${esc((classes || []).join(","))}"></div>`;
    const check = (key, label) =>
      `<label class="check"><input type="checkbox" data-field="${key}" ${w[key] ? "checked" : ""}> ${esc(pt(h, label))}</label>`;
    const themed = w.color === "theme";
    const colorField = f("color", `<div class="color-pick"><div class="seg">
        <button class="${themed ? "on" : ""}" data-action="color-mode" data-mode="theme">${esc(pt(h, "use_theme"))}</button>
        <button class="${themed ? "" : "on"}" data-action="color-mode" data-mode="own">${esc(pt(h, "own"))}</button></div>
        ${themed ? "" : `<input type="color" data-field="color" value="${esc(w.color || "#ffffff")}">`}</div>`);
    let fields = "";
    switch (w.type) {
      case "sensor":
      case "energy":
        fields = f("entity", picker("entity", ["sensor", "input_number", "number", "counter", "binary_sensor", "input_text"],
          w.type === "energy" ? ["power", "energy", "monetary"] : null))
          + `<div class="field-row">${f("icon", `<input type="text" data-field="icon" value="${esc(w.icon || "")}" placeholder="mdi:flash">`)}
             ${f("label", `<input type="text" data-field="label" value="${esc(w.label || "")}">`)}</div>`
          + `<div class="field-row">${f("unit", `<input type="text" data-field="unit" value="${esc(w.unit ?? "")}" placeholder="W">`)}
             ${f("decimals", `<input type="number" min="0" max="3" data-field="decimals" value="${esc(w.decimals ?? 0)}">`, "narrow")}
             ${colorField}</div>`;
        break;
      case "weather": fields = f("entity", picker("entity", ["weather"])) + colorField; break;
      case "calendar": fields = f("entity", picker("entity", ["calendar"])) + colorField; break;
      case "clock": fields = check("with_date", "with_date") + colorField; break;
      case "text":
        fields = f("text", `<input type="text" data-field="text" value="${esc(w.text || "")}" placeholder="{{ states('sensor.x') }}">`)
          + `<div class="field-row">${f("icon", `<input type="text" data-field="icon" value="${esc(w.icon || "")}" placeholder="mdi:heart">`)}${colorField}</div>`
          + check("scroll", "scroll");
        break;
      case "album": {
        const chosen = w.photos || [];
        const all = this._drawings || [];
        const np = this._dialog.newPhoto;
        fields = `<div class="field"><label>${esc(pt(h, "album_hint"))}</label>
          <div class="album">${all.length ? all.map((x) => {
            const i = chosen.indexOf(x.name);
            return `<button class="thumb ${i >= 0 ? "on" : ""}" data-action="album-toggle" data-name="${esc(x.name)}">
              <img src="data:image/png;base64,${x.data}" alt=""><span class="n">${i >= 0 ? i + 1 : ""}</span>
              <span class="cap">${esc(x.name)}</span></button>`;
          }).join("") : `<span class="muted">${esc(pt(h, "no_photos"))}</span>`}</div></div>
          ${np ? `<div class="newphoto"><ble-led-pixel-photo-frame class="album-frame"></ble-led-pixel-photo-frame>
            <div class="field-row">${f("photo_name", `<input type="text" class="photo-name" value="${esc(np.name)}">`)}
              <div class="field" style="flex:none;flex-direction:row;gap:8px">
                <button class="btn" data-action="album-cancel-photo">${esc(pt(h, "cancel"))}</button>
                <button class="btn primary" data-action="album-save-photo" ${np.busy ? "disabled" : ""}>${esc(pt(h, np.busy ? "converting" : "save_photo"))}</button>
              </div></div></div>`
            : `<button class="btn" data-action="album-add" style="margin-bottom:12px">${icon("mdi:image-plus", 18)} ${esc(pt(h, "add_photo"))}</button>`}
          <input type="file" accept="image/*" class="album-file" hidden>`;
        break;
      }
      case "drawing":
        fields = f("drawing", `<select data-field="drawing">${(this._drawings || []).map((x) => `<option ${x.name === w.drawing ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select>`);
        break;
      case "photo":
        fields = f("media", `<input type="text" data-field="media" value="${esc(w.media || "")}" placeholder="media-source://media_source/local/photo.jpg">`)
          + `<ble-led-pixel-photo-frame></ble-led-pixel-photo-frame>`;
        break;
      default:
        fields = f("action", `<select data-field="action" data-rerender="1">${SCREEN_ACTIONS.map((x) => `<option ${x === (w.action || "text") ? "selected" : ""}>${x}</option>`).join("")}</select>`)
          + ((w.action || "text") === "text"
            ? f("text", `<input type="text" data-field="text" value="${esc(w.text || "")}">`)
            : f("data", `<textarea data-field="data">${esc(w.data || "{}")}</textarea>`));
    }
    const cond = w.cond;
    const ops = [[">", ">"], ["<", "<"], ["=", "="], ["!=", "≠"], ["on", pt(h, "is_on")], ["off", pt(h, "is_off")]];
    const condHtml = w.type === "advanced" ? "" : `
      ${f("condition", `<div class="seg"><button class="${cond ? "" : "on"}" data-action="cond-mode" data-mode="always">${esc(pt(h, "always"))}</button>
        <button class="${cond ? "on" : ""}" data-action="cond-mode" data-mode="when">${icon("mdi:filter-outline", 16)} ${esc(pt(h, "when"))}</button></div>`)}
      ${cond ? `<div class="field">${picker("cond.entity", null)}</div>
        <div class="field-row"><div class="field"><select data-field="cond.op" data-rerender="1">
          ${ops.map(([v, l]) => `<option value="${esc(v)}" ${v === cond.op ? "selected" : ""}>${esc(l)}</option>`).join("")}
        </select></div>${["on", "off"].includes(cond.op) ? "" : `<div class="field"><input type="text" data-field="cond.value" value="${esc(cond.value ?? "")}" placeholder="${esc(pt(h, "value"))}"></div>`}</div>` : ""}`;
    const typeIcon = (WIDGETS.find((x) => x.type === w.type) || WIDGETS.at(-1)).icon;
    return `<h2>${icon(typeIcon, 24)} ${esc(pt(h, this._dialog.index >= 0 ? "edit_screen" : `w_${w.type}`))}</h2>
      <div class="field-row">${f("name", `<input type="text" data-field="name" value="${esc(w.name || "")}">`)}
        ${f("duration", `<input type="number" min="2" max="3600" data-field="duration" value="${esc(w.duration ?? 10)}">`, "narrow")}</div>
      ${fields}
      ${f("transition", `<select data-field="transition"><option value="">${esc(pt(h, "as_carousel"))}</option>${TRANSITION_CHOICES.map((x) => `<option value="${x}" ${x === w.transition ? "selected" : ""}>${esc(pt(h, `tr_${x}`))}</option>`).join("")}</select>`)}
      ${condHtml}
      <div class="actions">
        ${this._dialog.index >= 0 ? `<button class="btn" data-action="dialog-delete">${icon("mdi:delete-outline", 18)} ${esc(pt(h, "delete"))}</button>` : ""}
        <span class="grow"></span>
        <button class="btn" data-action="dialog-cancel">${esc(pt(h, "cancel"))}</button>
        <button class="btn primary" data-action="dialog-save">${esc(pt(h, "save"))}</button>
      </div>`;
  }

  /** Put entity pickers in the dialog: Home Assistant's own, or a searchable list. */
  _wireDialog() {
    const w = this._dialog?.widget;
    if (!w) return;
    this._wirePhotoFrame(w);
    this._wireAlbum();
    this.shadowRoot.querySelectorAll("[data-picker]").forEach((slot) => {
      const key = slot.dataset.picker;
      const domains = slot.dataset.domains ? slot.dataset.domains.split(",") : null;
      const classes = slot.dataset.classes ? slot.dataset.classes.split(",") : null;
      const current = key === "cond.entity" ? w.cond?.entity : w.entity;
      const set = (value) => {
        if (key === "cond.entity") w.cond = { ...(w.cond || {}), entity: value };
        else this._entityChosen(w, value);
      };
      if (customElements.get("ha-entity-picker")) {
        const el = document.createElement("ha-entity-picker");
        el.hass = this._hass;
        el.value = current || "";
        if (domains) el.includeDomains = domains;
        if (classes) el.includeDeviceClasses = classes;
        el.addEventListener("value-changed", (ev) => set(ev.detail.value));
        slot.append(el);
        return;
      }
      const id = `list-${key.replace(".", "-")}`;
      const states = this._hass.states;
      const options = Object.keys(states)
        .filter((e) => !domains || domains.includes(e.split(".")[0]))
        .filter((e) => !classes || classes.includes(states[e].attributes.device_class))
        .sort();
      slot.innerHTML = `<input type="text" list="${id}" value="${esc(current || "")}" placeholder="${esc((domains || ["sensor"])[0])}.…" style="width:100%">
        <datalist id="${id}">${options.map((e) => `<option value="${esc(e)}">${esc(states[e].attributes.friendly_name || "")}</option>`).join("")}</datalist>`;
      slot.querySelector("input").addEventListener("change", (ev) => set(ev.target.value.trim()));
    });
  }

  /** The photo album: pick a photo from this device, frame it, save it. */
  _wireAlbum() {
    const input = this.shadowRoot.querySelector(".dialog .album-file");
    if (!input) return;
    input.addEventListener("change", async () => {
      const file = input.files && input.files[0];
      if (!file) return;
      this._collectDialog();
      try {
        const data = await shrinkImage(file);
        if (!this._dialog) return;
        const name = file.name.replace(/\.[^.]*$/, "").toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^[-_]+|[-_]+$/g, "").slice(0, 40);
        this._dialog.newPhoto = { data, name: name || "foto", focus_x: 0.5, focus_y: 0.5, zoom: 1 };
      } catch (err) {
        this._toast(String(err.message || err));
      }
      this._render();
    });
    const np = this._dialog.newPhoto;
    const frame = this.shadowRoot.querySelector(".dialog .album-frame");
    if (!np || !frame) return;
    const [width, height] = this._dialog.size || [64, 16];
    frame.hass = this._hass;
    frame.ratio = width / height;
    frame.value = { focus_x: np.focus_x, focus_y: np.focus_y, zoom: np.zoom };
    frame.addEventListener("frame-changed", (ev) => Object.assign(np, ev.detail.value));
    frame.src = `data:image/jpeg;base64,${np.data}`;
    const name = this.shadowRoot.querySelector(".dialog .photo-name");
    name.addEventListener("input", () => { np.name = name.value; });
  }

  /** Turn the framed photo into pixel art at the display's size and save it. */
  async _saveAlbumPhoto() {
    const np = this._dialog?.newPhoto;
    if (!np || np.busy) return;
    this._collectDialog();
    const h = this._hass;
    const name = String(np.name || "").trim() || "foto";
    if ((this._drawings || []).some((x) => x.name === name) && !confirm(pt(h, "overwrite"))) return;
    np.busy = true;
    this._render();
    try {
      const [width, height] = this._dialog.size || [64, 16];
      const art = await h.callApi("POST", "ble_led_pixel/pixelart", {
        data: np.data, width, height, crop: "center", focus_x: np.focus_x, focus_y: np.focus_y, zoom: np.zoom,
      });
      const saved = await h.callApi("POST", "ble_led_pixel/drawings", { name, data: art.data });
      await this._loadDrawings();
      if (!this._dialog) return;
      const w = this._dialog.widget;
      w.photos = [...(w.photos || []).filter((x) => x !== saved.name), saved.name];
      this._dialog.newPhoto = null;
      this._toast(pt(h, "photo_saved"));
    } catch (err) {
      np.busy = false;
      this._toast(String(err?.body?.message || err?.message || err));
    }
    this._render();
  }

  /** The frame to choose the part of a photo screen's photo. */
  _wirePhotoFrame(w) {
    const frame = this.shadowRoot.querySelector(".dialog ble-led-pixel-photo-frame");
    if (!frame || w.type !== "photo") return;
    const [width, height] = this._dialog.size || [64, 16];
    frame.hass = this._hass;
    frame.ratio = width / height;
    if (w.focus_x != null) frame.value = { focus_x: w.focus_x, focus_y: w.focus_y, zoom: w.zoom || 1 };
    frame.addEventListener("frame-changed", (ev) => Object.assign(w, ev.detail.value));
    const show = async (media) => {
      frame.src = (await this._photoUrl(media)) || "";
    };
    const input = this.shadowRoot.querySelector('.dialog [data-field="media"]');
    input.addEventListener("change", () => {
      w.media = input.value.trim();
      delete w.focus_x; delete w.focus_y; delete w.zoom;
      frame.value = {};
      show(w.media);
    });
    show(w.media);
  }

  /** A URL the browser can show for a media id or URL, or null. */
  async _photoUrl(media) {
    if (!media) return null;
    if (/^https?:|^\//.test(media)) return media;
    try {
      const result = await this._hass.callWS({ type: "media_source/resolve_media", media_content_id: media });
      return this._hass.hassUrl ? this._hass.hassUrl(result.url) : result.url;
    } catch (err) {
      return null;
    }
  }

  /** Fill in what an entity tells about itself: name, icon, unit. */
  _entityChosen(w, entityId) {
    const prev = w.entity;
    w.entity = entityId;
    const st = this._state(entityId);
    if (!st || prev === entityId) return;
    const a = st.attributes || {};
    const field = (name) => this.shadowRoot.querySelector(`.dialog [data-field="${name}"]`);
    const name = field("name");
    if (name && (!name.value || name.value === pt(this._hass, `w_${w.type}`))) name.value = a.friendly_name || entityId;
    const iconField = field("icon");
    if (iconField && (!iconField.value || iconField.value === "mdi:flash")) {
      iconField.value = a.icon || DEVICE_CLASS_ICONS[a.device_class] || iconField.value;
    }
    const unit = field("unit");
    if (unit && !unit.value && a.unit_of_measurement) unit.value = a.unit_of_measurement;
    const decimals = field("decimals");
    if (decimals && a.device_class === "monetary") decimals.value = 2;
  }

  /** Read the dialog's fields into the widget being edited. */
  _collectDialog() {
    const w = this._dialog?.widget;
    if (!w) return;
    this.shadowRoot.querySelectorAll(".dialog [data-field]").forEach((el) => {
      const key = el.dataset.field;
      const value = el.type === "checkbox" ? el.checked : el.value;
      if (key.startsWith("cond.")) w.cond = { ...(w.cond || {}), [key.slice(5)]: value };
      else w[key] = value;
    });
  }
}

if (!customElements.get("ble-led-pixel-panel")) {
  customElements.define("ble-led-pixel-panel", BleLedPixelPanel);
}

globalThis.__bleLedPixelPanel = {
  moveItem, screensForService, screenToWidget, widgetToScreen, conditionExpr, positionKeys, wakeLevel, sparkleRank,
  transitionPixel, rainStart, THEMES, PANEL_VERSION,
};
