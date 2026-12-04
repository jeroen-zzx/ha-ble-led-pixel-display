# Roadmap

Status: ⬜ open · 🔄 bezig · ✅ klaar · 📤 PR ingediend · 🟢 gemerged upstream

Elke stap is één feature-branch en, als hij daarvoor geschikt is, één PR naar upstream.
Ontwerpkeuzes die tijdens het werk vallen, komen in [DECISIONS.md](DECISIONS.md).

## Stap 0 — Basis

| | Wat | Status |
|---|---|---|
| 0.1 | Fork, clone, remotes, deploy key, commit-identiteit | ✅ 2026-12-04 |
| 0.2 | Bestaande tests lokaal draaien (407 geslaagd, 1 overgeslagen: de JS-test zonder Node) | ✅ 2026-12-04 |
| 0.3 | Fork-documentatie (`docs/fork/`) | ✅ 2026-12-04 |
| 0.4 | Upstream v2.5.2 ongewijzigd in je eigen HA installeren en paneel 1 koppelen | ⬜ (Jeroen) |
| 0.5 | Paneel 2 uitpakken, koppelen en gegevens in [HARDWARE.md](HARDWARE.md) noteren | ⬜ (Jeroen) |

## Stap 1 — `send_image_bytes` (voorbereiding)

Branch: `feature/send-image-bytes`

Een API-methode (en eventueel een service) die afbeeldingsbytes accepteert in plaats van een
bestandspad, met dezelfde preview-registratie en "nieuwste wint"-logica als `send_image_file`.
Die laatste gaat er intern gebruik van maken. Klein, goed testbaar en upstream-vriendelijk.
Groepen en fotoconversie hebben dit nodig.

## Stap 2 — Panelgroep: dupliceren (mirror)

Branch: `feature/panel-group` (vanaf stap 1)

- Een nieuw soort config entry: **panelgroep**. Je kiest de leden (bestaande panelen) en de modus.
  Daarvoor komt er een keuzemenu in de config flow: "Paneel toevoegen" of "Groep toevoegen".
- De groep krijgt zijn eigen `text`-entiteit, preview, helderheid en aan/uit. De bestaande
  entity services werken ook op de groep, en elke actie gaat parallel naar alle leden.
- Er komt een gedeelde verzendlaag, zodat paneel en groep dezelfde interface hebben. Dat vermijdt
  `if group:`-takken door de hele code.

Open vragen: wat doet de groep als één lid offline is (overslaan of falen)?
Mogen leden tegelijk zelfstandig gebruikt worden?

## Stap 3 — Panelgroep: uitbreiden (span)

Branch: `feature/panel-group-span` (vanaf stap 2)

- Modus `span_horizontal` (later eventueel verticaal of een raster). Het canvas wordt de som van
  de leden, bij ons 128×16.
- Afbeeldingen en indelingen worden op het volle canvas gerenderd, per frame in stukken geknipt
  en tegelijk verstuurd.
- **Tekst die het paneel zelf tekent, kan niet over twee panelen lopen.** In span-modus renderen
  we tekst dus zelf (via de composer) als GIF, en knippen die in stukken.
- Met echte hardware meten: hoeveel lopen de twee helften uit elkaar bij scrollen? Hoe lang duurt
  het versturen van twee GIF's? Komt er een herstart- of synchronisatietruc?

## Stap 4 — Foto → pixelart

Branch: `feature/pixel-art-conversion` (vanaf stap 1)

- Een conversiepijplijn: uitsnede (midden, of een gekozen punt), contrast en verzadiging opvoeren,
  verkleinen met een pixel-vriendelijke methode, en terugbrengen tot N kleuren of een vast palet
  (bijvoorbeeld het galerijpalet). Dithering is optioneel, en staat standaard uit.
- Bronnen: een bestand, een URL, of een **media-source** van HA. Met dat laatste kun je vanuit de app
  uploaden via *Media → Lokale media*.
- Eerst als preview bekijken, daarna versturen. Dit werkt ook voor groepen (na stap 3: 128×16).

## Stap 5 — Tekenkaart

Branch: `feature/pixel-editor-card`

Een Lovelace-kaart met een pixelraster ter grootte van het paneel of de groep. Functies:
penseel, kleuren, gum, vullen en "foto als ondergrond". Tekeningen kun je opslaan als favoriet en
gebruiken in automations. Daarvoor is nog een opslagkeuze nodig: een HA-`Store` of bestanden.

## Stap 6 — Carrousel en meldingen

Branch: `feature/carousel`

- "Apps" (klok, sensorwaarde met icoon en drempelkleur, tekst, afbeelding), elk met een duur.
  Die rouleren per paneel of groep.
- Meldingen met prioriteit en duur onderbreken de carrousel. Dit bouwt voort op het
  "nieuwste wint"-mechanisme dat er al is.
- Instellen vanuit de app: een options flow of een eigen kaart. Ontwerp volgt.

## Ideeën voor later

- Nachtstand: helderheid volgt de zon of een schema.
- Uit als er niemand thuis is.
- Kleine upstream-fix: `send_mdi_icon` en `send_layout` gebruiken de afmeting-override niet.
- Bijwerken voor de verouderde Pillow-functie `Image.getdata` (verdwijnt in Pillow 14).
