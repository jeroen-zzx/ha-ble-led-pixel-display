# Installeren in Home Assistant (fork-versie)

Dit is de integratie van upstream plus onze uitbreidingen (groepen, foto → pixelart,
tekenkaart, carrousel en meldingen). Domein en entiteiten zijn hetzelfde als upstream, dus
bestaande panelen en automations blijven werken.

## 1. Bestanden neerzetten

1. Download de zip van `fork-main`:
   <https://github.com/jeroen-zzx/ha-ble-led-pixel-display/archive/refs/heads/fork-main.zip>
2. Pak hem uit en kopieer de map `custom_components/ble_led_pixel` naar
   `/config/custom_components/ble_led_pixel` in HA (via de Samba-, Studio Code Server- of
   File editor-add-on). Een bestaande map van die naam vervang je helemaal.
3. Installeer **niet** daarnaast de upstream-versie via de Marketplace of HACS. Staat hij daar
   al: laat de bestanden vervangen zoals hierboven, en negeer een "update" die HACS aanbiedt
   (die zet upstream terug). Onze versie heet `2.6.0-fork.5`.
4. Herstart Home Assistant (*Instellingen → Systeem → Herstarten*).
5. Ververs de browser (of de app) hard, zodat de nieuwe kaarten geladen worden.

## 2. Panelen koppelen

*Instellingen → Apparaten en diensten → Integratie toevoegen → BLE LED Pixel Display*.
HA vindt de panelen (`LED_BLE_…`) via Bluetooth. Voeg ze één voor één toe.

## 3. De pagina "LED Panels"

Na het toevoegen van het eerste paneel staat **LED Panels** in de zijbalk (alleen voor
beheerders; ververs de browser als hij niet meteen verschijnt). Daar beheer je alles:
overzicht, tekenen, carrousel en meldingen.

## 4. Wat je daarna kunt testen

| Wat | Hoe |
|---|---|
| Groep maken | Integratie nog eens toevoegen → **Groep toevoegen** → beide panelen, modus *mirror*, *naast elkaar*, *boven elkaar* of *2×2*, daarna de volgorde (daar kun je panelen ook omwisselen) |
| Tekst op de groep | De **Display** van de groep: typ tekst |
| Foto | Upload onder *Media → Lokale media*, dan actie `ble_led_pixel.send_photo` met de media-kiezer |
| Tekenen | Dashboard → kaart toevoegen → **BLE LED Pixel Editor** → Display-entiteit van paneel of groep |
| Carrousel | Actie `ble_led_pixel.carousel_add_screen` (een paar keer), dan de schakelaar **Carousel** aan |
| Melding | Actie `ble_led_pixel.show_notification` met tekst en prioriteit |

Voorbeelden staan in de README, in de secties *Panel groups*, *Photos as pixel art*,
*Pixel editor card* en *Carousel and notifications*.

## 5. Terugmelden

Noteer wat opvalt in [ROADMAP.md](ROADMAP.md) onder "Wat na de test nog open staat", of
vertel het Claude. Handig bij fouten: *Instellingen → Systeem → Logboeken*, filter op
`ble_led_pixel`. Meer detail krijg je met dit in `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.ble_led_pixel: debug
```
