# Testhardware

## Panelen

| # | Wat | Advertentienaam | Resolutie | Device type | Status |
|---|---|---|---|---|---|
| 1 | B.K. Light "LED fun screen", Action, ACT1025 | `LED_BLE_F6D6534B` | 64×16 | 131 (LED type 3) | In gebruik, getest |
| 2 | Hetzelfde model | `LED_BLE_112F9469` | 64×16 | 131 | In gebruik, getest |

Gegevens van paneel 1 (uitgelezen met pypixelcolor 0.5.0, 2026-12-04):
- Password flag: `0`; alle commando's werkten, er is dus geen wachtwoord actief.
- MCU-/BLE-versie: niet uitgelezen door pypixelcolor (`unknown`).
- macOS gebruikt een eigen UUID in plaats van het MAC-adres:
  `851E4742-E507-79FE-2C6C-773107D624F2`. Die UUID geldt alleen voor deze Mac.

Paneel 2: macOS-UUID `4F473A8F-81E7-B5F1-AB6B-EF4A8A2CD861`.

## Bluetooth in de woning

Home Assistant heeft op de plek waar de panelen komen een werkende Bluetooth-verbinding met een
SwitchBot-luchtreiniger. Daarom verwachten we daar geen problemen met het bereik.

## Bevestigde feiten

- 2026-12-04: tekst (scroll links, kleur `00c8ff`), helderheid en aan/uit werken via
  pypixelcolor vanaf de Mac.
- 2026-12-04: beide panelen tegelijk vanaf de Mac verbonden en als één 64×32-scherm
  (boven elkaar) aangestuurd: een stilstaand beeld en een GIF-animatie, in twee helften
  geknipt en tegelijk verstuurd. Verzenden duurde 0,1 s (PNG) en 0,7 s (GIF, 60 frames);
  het verschil tussen de panelen was 0,05 s en 0,00 s.
- Het paneel accepteert maar één BLE-verbinding tegelijk. Als de telefoon-app verbonden is,
  stopt het paneel met adverteren.
