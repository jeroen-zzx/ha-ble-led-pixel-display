# Ontwikkelen

## Remotes

```text
origin    git@github.com:jeroen-zzx/ha-ble-led-pixel-display.git   (fork, pushen via deploy key)
upstream  https://github.com/sphings79/ha-ble-led-pixel-display.git (alleen fetch; push = DISABLED)
```

Eenmalige instellingen in deze clone (staan in `.git/config`, niet in de repo):

```bash
git config core.sshCommand "ssh -i ~/.ssh/ipixel_fork_deploy -o IdentitiesOnly=yes"
```

```bash
git remote set-url --push upstream DISABLED
```

## Upstream bijhouden

```bash
git fetch upstream && git switch main && git merge --ff-only upstream/main && git push origin main
```

Daarna `fork-main` bijwerken met `git switch fork-main && git merge main`.

## Nieuwe feature beginnen

```bash
git switch main && git switch -c feature/<naam>
```

Per feature-branch, voordat hij af is:
1. Code + tests (`tests/test_<feature>.py`, met het stub-patroon uit `tests/ha_stubs.py`).
2. `services.yaml` + `strings.json` + `translations/en.json` en `de.json` bijgewerkt.
3. README-sectie (Engels) en een `CHANGELOG.md`-sectie `## [Unreleased]` in de stijl van
   het project (vetgedrukte samenvatting, dan uitleg). Let op: de volgorde in het bestand is
   gemengd. De 1.x-versies staan van oud naar nieuw; het 2.x-blok staat daarna van nieuw naar oud.
   Een nieuwe sectie komt dus direct **boven `## [2.5.2]`** (nu rond regel 603).
4. Een regel in [ROADMAP.md](ROADMAP.md) en, als er iets te kiezen viel, in
   [DECISIONS.md](DECISIONS.md). Die twee staan op `fork-main`, niet op de feature-branch.

## Tests

De tests hebben geen volledige Home Assistant nodig: `tests/ha_stubs.py` vervangt de
benodigde onderdelen. Upstream draait de tests in CI op Python 3.13 met:

```bash
pip install pytest voluptuous "pypixelcolor>=0.5.0,<0.6"
```

```bash
python -m compileall -q custom_components && python -m pytest -q
```

Stand op `main` (v2.5.2), 2026-12-04, Python 3.15 lokaal: **407 geslaagd, 1 overgeslagen.**
De overgeslagen test is de JavaScript-test van de dashboardkaart (`tests/js/`). Die heeft
Node.js nodig (`node --test tests/js`), en Node.js staat niet op deze Mac.
Pillow meldt dat `Image.getdata` verouderd is (verdwijnt in Pillow 14, 2027-10); dat komt uit de
bestaande code.

Lokale venv: houd die **buiten OneDrive** (OneDrive synchroniseert anders duizenden bestanden),
bijvoorbeeld in `~/.venvs/ble-led-pixel`. Installeer ook de `requirements` uit `manifest.json`
(onder andere `bleak`), anders falen 17 testbestanden al bij het laden.

Claude Code: `pip install` faalt binnen de sandbox met een TLS-fout (OSStatus -26276) via de
proxy; draai die ene opdracht buiten de sandbox.

## In Home Assistant kijken

Claude kan via de ha-mcp-server van Jeroen in HA kijken (log, entiteiten, acties aanroepen).
Het adres staat niet in de repo (het bevat een geheime sleutel); vraag het aan Jeroen. Vanuit
Claude Code werkt het alleen buiten de sandbox (die blokkeert het lokale netwerk).

Een fout "werkt niet" op de pagina na een update: kijk eerst of de browser nog de oude
versie draait (tabblad dat al open stond). Ctrl+F5 / herladen lost dat op. HA zet de versie in
de URL van het script, dus een nieuw geopende pagina haalt altijd de nieuwe.

**Valkuil: contextvariabelen en werkthreads.** `hass.async_add_executor_job` draait in een
werkthread die de contextvariabelen van de event loop *niet* ziet. Lees zo'n variabele (zoals de
overgang van de carrousel) dus vóór de executor-aanroep en geef hem mee. Tests die executor-jobs
direct uitvoeren zien dit niet; laat zo'n test een echte thread gebruiken (`run_in_executor`).

## Testen op echte hardware

Bluetooth werkt vanaf deze Mac **alleen via het Terminal-paneel** van de Claude-app, niet via de
gewone shell van Claude Code. Die shell wordt door macOS afgebroken (SIGABRT, exitcode 134),
omdat de app geen Bluetooth-toegang heeft.

Snel test via pypixelcolor:

```bash
pypixelcolor --scan
```

```bash
pypixelcolor -a 851E4742-E507-79FE-2C6C-773107D624F2 -c send_text "test"
```

Testen in Home Assistant: kopieer `custom_components/ble_led_pixel` van de `fork-main`-branch
naar `/config/custom_components/` en herstart HA. Let op: de upstream-versie uit HACS of de
Marketplace heeft hetzelfde domein (`ble_led_pixel`), dus installeer niet beide tegelijk.

## Valkuilen op deze Mac

- **OneDrive en branches wisselen.** Op een `feature/*`-branch bestaat `docs/fork/` niet. Na
  terugschakelen naar `fork-main` maakt OneDrive soms een kopie `docs/fork 2/`. Vergelijk die
  met `git archive fork-main docs/fork` en verwijder hem als hij gelijk is.
- **Startfuncties in HA.** Een gewone functie die aan `async_at_started` (of een andere
  HA-helper) wordt gegeven zonder `@callback`, draait in een werkthread. Daar weigert HA taken
  en timers te starten, zonder dat het op de pagina zichtbaar is. Gebruik `async def` of
  `@callback` (de teststubs maken `callback` tot een no-op, dus test met `async def`).
- **Geen Node.js.** De JavaScript-tests (`node --test tests/js`) worden hier overgeslagen. De
  pure functies van de pagina en kaarten zijn ook in de browser te controleren via
  `globalThis.__bleLedPixelPanel` en `globalThis.__bleLedPixelEditorCard`, met een nep-`hass`
  in een HTML-pagina die via `python3 -m http.server` geserveerd wordt.
