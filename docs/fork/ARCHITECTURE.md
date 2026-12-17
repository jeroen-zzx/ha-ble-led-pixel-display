# Architectuur van de bestaande integratie

Stand: upstream v2.5.2 (`ce317ca`), 2026-12-04. Paden zijn relatief aan
`custom_components/ble_led_pixel/`. Regelnummers kunnen verschuiven; zoek dan op de naam.

## Eén config entry = één paneel

- `async_setup_entry` (`__init__.py`) maakt per paneel één `BleLedPixelAPI(hass, address, entry)`
  aan. Daarna probeert het tot 15 s te verbinden en laadt het de preview.
- De API staat in `hass.data[DOMAIN][entry.entry_id]` **en** in `entry.runtime_data`. Platforms en
  services lezen `hass.data`.
- Platforms: switch, text, sensor, select, number, button, light, image.
- `async_setup` (domeinniveau) bouwt de font-index, registreert de services eenmalig en serveert de
  dashboardkaart (`card.py`, `www/ble-led-pixel-card.js`, met `add_extra_js_url`).
- Er bestaat **geen** concept van meerdere panelen samen, groepen of een planner/carrousel.

## `api.py` — `BleLedPixelAPI`

- **Afmetingen:** `get_device_info()` vraagt ze aan het paneel en cachet het antwoord.
  `_resolved_dimensions(info)` past de override uit de opties toe.
  Let op: `send_mdi_icon` en `send_layout` lezen `device_info["width"]` rechtstreeks,
  zonder de override. Dat is inconsistent, en mogelijk een kleine upstream-fix waard.
- **Verzendmethodes:** `display_text` (PIL-tekst als afbeelding), `display_text_pypixelcolor`
  (tekst die het paneel zelf tekent), `send_mdi_icon`, `send_layout`, `send_image_file(path, ...)`,
  `show_gallery_image`, slots, presets/scorebord/timers, `set_power`, `set_brightness`, enz.
- **Er is geen methode die afbeeldingsbytes accepteert.** Het pad is:
  bytes → `_make_image_plan(...)` (in de executor) → `self._bluetooth.send_plan(plan, still_current=...)`.
  `send_image_file` leest eerst een bestand. Voor groepen en fotoconversie hebben we een
  `send_image_bytes` nodig.
- **"Nieuwste wint":** `_claim_content()` verhoogt `_content_generation` en geeft een
  `still_current`-functie terug. Een verzending die wordt ingehaald voordat hij de lock krijgt,
  vervalt. Een carrousel die via deze route verstuurt, wordt dus vanzelf onderbroken door een
  handmatige verzending.
- **Preview:** `_record_image(still_current, data, content_type, **meta)` →
  `PanelPreview.set_image`; `_record_placeholder` voor wat het paneel zelf tekent (klok, slots).

## `bluetooth/client.py`

- `send_plan` neemt één `asyncio.Lock` per paneel en roept de `send_plan` van pypixelcolor aan
  met de AckManager. Er is geen wachtrij-object; de lock plus "nieuwste wint" doet dat werk.
- `restoring()`: herstel na een herstart wijkt voor live verzendingen.

## Services (`services.py`, `services.yaml`)

- Bijna alles zijn **entity services op het `text`-platform** (`async_register_platform_entity_service`,
  `entity_domain=Platform.TEXT`). Je target `text.<paneel>_display`. Die entiteit
  (`text.py`, `BleLedPixelTextDisplay`) roept `self._api.<methode>` aan.
- Twee admin-services (`set_password`, `send_raw_command`) lossen hun doelen op via
  `_async_target_panels`: entity → registry → config entry → API. Een groep-service kan die
  resolver hergebruiken.
- De namen en beschrijvingen van de services staan alleen in `services.yaml`;
  `strings.json` heeft geen `services`-sectie.

## `device/composer.py` — indelingen

- `build_layout_media(canvas_width, canvas_height, session, ...) -> (bytes, ".png"|".gif")`.
  Het canvas mag **elke grootte** hebben. 128×16 renderen en daarna per frame splitsen is dus
  eenvoudig. Het resultaat is gecodeerde bytes: om te splitsen decoderen we die, of we maken een
  interne helper die frames en duur teruggeeft.
- Animaties: frames worden gesynchroniseerd via de LCM, met een maximum van 240 frames
  (`MAX_ANIMATION_FRAMES`). Identieke frames worden samengevoegd, en elk frame wordt teruggebracht
  tot 32 kleuren (MEDIANCUT).
- Tekst met inline-markup: `render_rich_text` (`[#rrggbb]`, `[mdi:x]`).

## Preview en kaart

- `PanelPreview` (`preview.py`) bewaart de laatste afbeelding plus metadata in een HA-`Store`.
  De `image`-entiteit (`image.py`) serveert die vergroot (ongeveer 256 px).
- De kaart (`www/ble-led-pixel-card.js`) verkleint dat beeld weer, tekent het als LEDs op een
  canvas en bootst de scroll-, knipper- en ademeffecten na. Hij heeft een editor-element, en
  vertalingen en/de in een eigen `TEXTS`-tabel.
- `preview.fit_image` doet hetzelfde schalen als pypixelcolor (LANCZOS, gecentreerd, zwart).

## Afbeeldingen schalen en pixelart

- Het schalen naar het paneel gebeurt **in pypixelcolor** (`send_image_hex(..., resize_method)`),
  via `device/image.py:make_image_command`.
- Er is in de runtime-code nergens dithering of paletreductie, behalve de 32-kleuren MEDIANCUT
  voor indelings-GIF's. Foto → pixelart is dus nieuw.
- `tools/pixelart.py` is een hulpmiddel om de galerij te maken: een vast palet van 18 kleuren,
  een 3×5-font en een `Canvas`. Het palet kan dienen als standaardpalet voor de conversie.

## Tests

- `tests/conftest.py` + `tests/ha_stubs.py`: Home Assistant, aiohttp, bleak_retry_connector en
  resvg_py worden gestubd. Elke naam wordt een lege klasse, en `*Error`-namen worden Exceptions.
- Patroon: `BleLedPixelAPI.__new__(...)` en dan de velden zelf invullen, met een nep-Bluetooth die
  `send_plan` opvangt (zie `tests/test_preview.py`). Coroutines draaien met `asyncio.run`.
- Service-tests monkeypatchen `services.service` en `services.er` (zie `tests/test_raw_command.py`).
- `tests/test_translations.py` eist dat `strings.json` en `translations/{en,de,fr}.json` dezelfde
  sleutels en placeholders hebben.

## Conventies

- `from __future__ import annotations`, volledige typehints (`X | None`), `_LOGGER` met %-argumenten.
- Google-docstrings, en commentaar dat uitlegt *waarom*.
- Blokkerend PIL-werk via `hass.async_add_executor_job`.
- API-verzendmethodes geven een bool terug; entiteiten gooien `HomeAssistantError` of
  `ServiceValidationError`.
- Verwijderde entiteiten worden opgeruimd via `REMOVED_ENTITIES` (`__init__.py`).
- Versies: `manifest.json` 2.5.2; de kaart heeft een eigen `VERSION` ("2.5.0").

## Toevoegingen in de fork

| Bestand | Wat |
|---|---|
| `group.py` | `PanelGroup`: leden, modus, canvasgrootte, `async_each` (parallel naar leden) |
| `group_entities.py` | Display, aan/uit, helderheid en preview van een groep |
| `group_span.py` | Renderen op het hele canvas en in stukken knippen (`split_media`), per actie |
| `pixelart.py` | Foto → pixelart: uitsnede, contrast, verkleinen, kleuren reduceren |
| `photo.py` | Foto lezen uit bestand, URL of media-source (veilig binnen de map) |
| `image_data.py` | Base64-afbeelding uit een actie decoderen |
| `http_api.py` | `/api/ble_led_pixel/pixelart`, `/drawings`, `/overview` en `/group_layout` |
| `drawings.py` | Opgeslagen tekeningen (PNG in de config-map) |
| `carousel.py` | Carrousel en meldingen: lus, prioriteiten, opslag, acties (mixin) |
| `carousel_entities.py` | Carrousel-schakelaar, -sensor en "volgende"-knop |
| `wakelight.py` | Wekker: schema rood → groen → uit, handmatige kleur, pint een scherm op de carrousel en speelt het effect af |
| `transitions.py` | Overgangen tussen carrouselschermen: per pixel oud → nieuw, als GIF die het paneel zelf afspeelt |
| `walkers.py` | Diertjes die over het paneel lopen: de tekeningen, de wandeling als GIF, het schema per paneel |
| `wake_effects.py` | Wekkereffecten: per pixel een volgorde (`rank`) en de afbeelding op een moment van het effect |
| `www/ble-led-pixel-panel.js` | De pagina "LED Panels": kaarten, detailpagina, schermformulieren, wekker |
| `www/ble-led-pixel-editor-card.js` | De tekenkaart |

De carrousel wordt per config entry gemaakt in `async_setup_entry`, vóór de platforms, en
staat in `hass.data["ble_led_pixel_carousels"][entry_id]`. Hij start pas als HA helemaal
gestart is.
