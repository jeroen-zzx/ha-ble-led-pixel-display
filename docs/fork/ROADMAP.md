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

## Branches en volgorde

Alle stappen zijn gebouwd op 2026-12-04, nog **niet getest op echte hardware of in HA**.
De branches zijn gestapeld: elke branch begint op de vorige. Een PR naar upstream gaat dus in
deze volgorde, of een branch wordt eerst op `main` gerebased.

```
main ── send-image-bytes ── panel-group ── pixel-art ── pixel-editor-card ── carousel ── group-layouts ── manage-panel ── group-size ── flow-menu-fix ── panel-redesign ── carousel-start-fix ── wake-effects ── photo-album ── startup-log-fix ── carousel-style ── transition-thread-fix ── wake-ramp-walkers
                                                                                                                                                                                                                                                                                                              │
fork-main (docs + alles hierboven, versie 2.6.0-fork.18) ◄────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Stap 2 en 3 zitten samen in één branch, `feature/panel-group`: mirror en span delen
config flow, entiteiten en verzendlaag (zie [D-006](DECISIONS.md)).

| Stap | Branch | Wat | Status |
|---|---|---|---|
| 1 | `feature/send-image-bytes` | `send_image_bytes()`: afbeeldingsbytes versturen, met preview en "nieuwste wint" | 🔄 gebouwd, wacht op test |
| 2+3 | `feature/panel-group` | Panelgroep: mirror en naast elkaar (span, 128×16); `render_layout()` | 🔄 gebouwd, wacht op test |
| 4 | `feature/pixel-art` | `send_photo` (foto → pixelart), `send_image_data`, endpoint `/api/ble_led_pixel/pixelart` | 🔄 gebouwd, wacht op test |
| 5 | `feature/pixel-editor-card` | Tekenkaart, opgeslagen tekeningen, `show_drawing` | 🔄 gebouwd, wacht op test |
| 6 | `feature/carousel` | Carrousel van schermen en meldingen met prioriteit | 🔄 gebouwd, wacht op test |
| 6b | `feature/group-layouts` | Groepen ook boven elkaar (64×32) en als 2×2-raster (128×32); posities omwisselen in de volgordestap | 🔄 gebouwd, wacht op test |
| 6c | `feature/manage-panel` | Pagina "LED Panels" in de zijbalk: overzicht, tekenen, carrousel-editor, meldingen | 🔄 gebouwd, getest in de browser met nep-HA |
| fix | `feature/group-size` | Groep kent zijn totale grootte meteen (tekenkaart en foto kregen eerst 64×16) | 🔄 gevonden bij de eerste test in HA |
| fix | `feature/flow-menu-fix` | "Item toevoegen" gaf "doesn't support step choose" | 🔄 gevonden bij de eerste test in HA |
| 6d | `feature/panel-redesign` | Pagina opnieuw ontworpen (in de stijl van roommind): kaart per scherm, detailpagina, indeling/draaiing aanpassen, carrouselschermen via formulieren (sensor, energie, weer, agenda...) met "alleen als"-voorwaarde; wekker rood/groen | 🔄 gebouwd, getest in de browser met nep-HA |
| fix | `feature/carousel-start-fix` | Carrousel en wekker startten nooit (startfunctie liep in een werkthread); rood/groen-knop toont de kleur opnieuw; dialoog niet meer doorzichtig. Erbij: knop "Gelijkzetten" voor groepen en een kader om het deel van een foto te kiezen (`zoom`) | 🔄 gevonden bij de test in HA; nieuwe delen getest in de browser |
| 6e | `feature/wake-effects` | Wekker gaat rustig aan: per kleur een effect (in één keer, vervagen, laadbalk links/rechts, opkomend water, cirkel van binnen naar buiten, van buiten naar binnen, zonsopkomst, twinkelen) en aantal minuten; kleursterkte in % voor minder licht dan de laagste helderheid | 🔄 gebouwd, getest met unittests en in de browser met nep-HA |
| 6f | `feature/photo-album` | Fotoalbum-scherm: foto van telefoon kiezen, kader, opslaan als pixelart (bij de tekeningen); album toont elke ronde de volgende foto, om de beurt met andere schermen (`rotate`) | 🔄 gebouwd, getest met unittests en in de browser met nep-HA |
| fix | `feature/startup-log-fix` | Twee fouten in het HA-log bij elke start: pagina dubbel geregistreerd, `group.py` gezien als groepsplatform van HA | 🔄 gevonden in het log van HA via ha-mcp |
| 6g | `feature/carousel-style` | Overgangen tussen carrouselschermen (klapklok, pixel voor pixel, inregenen, opzij duwen, omhoog schuiven, laadbalk, cirkel, vervagen, willekeurig) en kleurthema's (4 kleuren, 7 kant-en-klaar + eigen) | 🔄 gebouwd, getest met unittests en in de browser met nep-HA; GIF-tijd gemeten op test1 (1,4 s); nog bekijken op het paneel |
| fix | `feature/transition-thread-fix` | Overgangen speelden nooit: de instelling werd gelezen in een werkthread, die de contextvariabele van de carrousel niet ziet | 🔄 gevonden in HA (verzendtijd 0,25 s i.p.v. ~1,4 s) |
| 6h | `feature/wake-ramp-walkers` | Wekker: helderheid opbouwen (start, duur, van/tot, ook van licht naar donker en dan uit). Diertjes (konijn, kikker, bij, eend, paard of een eigen tekening) die af en toe over het paneel lopen, alleen tussen twee tijden | 🔄 gebouwd, getest met unittests en in de browser met nep-HA; nog bekijken op het paneel |
| fix | `feature/wake-ramp-walkers` | Op het paneel bewoog bij een wandeling alleen een strook (de kop van de eend): GIF-frames bevatten alleen het gewijzigde deel, dat de firmware verkeerd tekent. Nu hele frames (`disposal=2`), net als scrollende tekst; geldt ook voor de overgangen | 🔄 gevonden bij de test op kinderkamerLed01 |
| fix | `feature/wake-ramp-walkers` | Eend werd een oranje spoor: de firmware gebruikt alleen de eerste kleurtabel van een GIF, Pillow gaf elk frame een eigen tabel. Nu één palet voor alle frames (`transitions.save_gif`). Diertjes lopen standaard over een donker paneel (`keep_background`) | 🔄 gevonden met een foto van het paneel |
| fix | `feature/wake-ramp-walkers` | Wandeling haperde nog (video): pypixelcolor codeert elke GIF opnieuw met een palet per frame, waardoor het gedeelde palet verdween. Eigen GIFs gaan nu ongewijzigd naar het paneel (`as_is`) | 🔄 gevonden met een video van het paneel |
| 6i | `feature/page-tabs` | Pagina per paneel in tabbladen (Bediening, Carrousel, Wekker, Diertjes, Instellingen); wat uit staat toont alleen de schakelaar; *Wat hij doet* en labels op de overzichtskaarten; overgang ook voor getypte tekst (`transition_text`); lichtende tekst en groepsstukken via dezelfde GIF-schrijver (`gif.py`) | ✅ |
| 6j | `feature/schedule` | Upstream (sphings79, 8 commits) samengevoegd. Weekschema in lagen (niet storen, carrousel, diertjes met frequentie, helderheid) met vrije dagkeuze, controle op overlap met niet storen en een uitkomstregel; wekker gaat voor. Diertjes: varken, hond, poes, aap, `count` per tijdvak, willekeurig, keuze blijft staan, lege achtergrond na de wekker. Eigen loopfiguurtjes (2 vormen + beweging). Tekenen per paneel; foto opslaan en verwijderen. Pagina voor alle gebruikers | 🔄 gebouwd, getest met unittests en in de browser met nep-HA; nog bekijken op het paneel |
| 7 | — | Testen in HA met beide panelen ([INSTALL.md](INSTALL.md)); bevindingen hieronder | ⬜ (Jeroen) |

## Wat na de test nog open staat

- **Span:** hoeveel lopen de twee helften uit elkaar bij scrollende tekst? Zo ja: een
  synchronisatietruc zoeken (bijvoorbeeld beide eerst leegmaken en dan tegelijk sturen).
- **Groep met een offline lid:** nu slaagt een actie als minstens één lid hem uitvoert;
  de fout van het andere lid staat in het log. Is dat wat we willen?
- **Carrousel:** zijn de standaardduren (scherm 10 s, melding 8 s) prettig? Hoe snel is een
  wissel via Bluetooth in de praktijk (een GIF-scherm duurt langer dan tekst)?
- **Tekenkaart:** werkt tekenen met de vinger goed op de telefoon? Is 12 px per LED een goede maat?
- **Pixelart:** de slimme uitsnede beoordelen op echte foto's.
- **Overgangen:** speelt het paneel de overgang één keer en blijft het nieuwe beeld dan staan
  (laatste GIF-frame van 10 minuten)? Of herhaalt de firmware de GIF toch na korte tijd?

- **Diertjes:** hoe lang duurt het versturen van een wandeling (~17 KB, ~40 frames) via
  Bluetooth, en loopt het diertje vloeiend? Speelt het één keer en blijft het beeld dan staan?
- **Helderheid opbouwen:** zijn de laagste stappen (1, 2, 3 %) zichtbare sprongen? Zo ja: onderaan
  eerst de kleursterkte laten oplopen.

## Ideeën voor later

- Nachtstand: helderheid volgt de zon of een schema.
- Uit als er niemand thuis is.
- Kleine upstream-fix: `send_mdi_icon` en `send_layout` gebruiken de afmeting-override niet.
- Bijwerken voor de verouderde Pillow-functie `Image.getdata` (verdwijnt in Pillow 14).
- `nl`-vertaling van de integratie als losse PR (de tekenkaart heeft al Nederlandse teksten).
