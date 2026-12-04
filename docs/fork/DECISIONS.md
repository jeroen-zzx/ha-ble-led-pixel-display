# Beslislog

Elke beslissing krijgt een nummer en wordt niet herschreven. Als we later van gedachten
veranderen, komt er een nieuwe beslissing bij die naar de oude verwijst.

Opbouw: **Besluit** – **Waarom** – **Alternatieven** – **Gevolgen**.

---

## D-001 Verder bouwen op sphings79 in plaats van een eigen integratie

*Datum: 2026-12-04*

**Besluit:** we forken `sphings79/ha-ble-led-pixel-display` en bouwen daarop verder.

**Waarom:** die integratie ondersteunt het Action "LED fun screen" (ACT1025, 64×16) al
expliciet. Hij wordt actief onderhouden (v2.5.2, 29-11-2026), heeft 400+ tests en heeft
al wat wij als basis nodig hebben: Bluetooth-discovery en koppelen, tekst, afbeeldingen,
GIF, iconen, indelingen en een preview-kaart.

**Alternatieven:**
- *Eigen integratie op pypixelcolor* (een eerste versie, `ipixel_led`, werkte tegen een
  gesimuleerde balk). Afgewezen: we zouden veel opnieuw bouwen.
- *cagcoach/ha-ipixel-color*: het origineel, maar sinds december 2025 niet meer onderhouden.
- *Een aparte "hub"-integratie bovenop sphings79*: afhankelijk van hun publieke acties, en
  dingen als het splitsen van frames over panelen passen slecht via service-calls.

**Gevolgen:** de code is GPL-3.0; onze toevoegingen daarin ook. We werken in kleine,
afzonderlijk indienbare stappen, zodat upstream ze kan overnemen.

---

## D-002 Branchmodel

*Datum: 2026-12-04*

**Besluit:**
- `main` volgt `upstream/main` exact. Hier committen we niets zelf.
- Elke stap krijgt een branch `feature/<naam>`, gemaakt vanaf `main` (dus vanaf upstream).
  Zo bevat een PR naar upstream alleen die ene feature, zonder onze fork-documentatie.
- `fork-main` = `main` + `docs/fork/` + de features die we zelf al willen draaien. Dit is
  wat in onze eigen Home Assistant komt.
- Pushen naar de upstream-remote is lokaal uitgeschakeld (`pushurl = DISABLED`).

**Waarom:** PR's blijven schoon en klein, en onze eigen notities lekken niet naar upstream.

**Alternatieven:** alles op `main` en per PR cherry-picken. Dat is foutgevoelig.

**Gevolgen:** een feature die op een andere feature voortbouwt, gaat vanaf die
feature-branch verder en wordt pas ingediend als de eerdere is gemerged. Als upstream een
nieuwe versie uitbrengt: `main` bijwerken, `fork-main` daarop rebasen of mergen.

---

## D-003 Taal van de documentatie

*Datum: 2026-12-04*

**Besluit:** `docs/fork/` is in het Nederlands. Alles wat naar upstream gaat (code,
commentaar, README, CHANGELOG, `services.yaml`, commitberichten, PR-teksten) is in het Engels.
Vertalingen leveren we in `en`, `de` en `fr`, zoals het project dat al doet
(`tests/test_translations.py` dwingt gelijke sleutels af). Een `nl`-vertaling is een mogelijke
losse PR.

---

## D-004 Commit-identiteit

*Datum: 2026-12-04*

**Besluit:** commits in deze repo gebruiken het GitHub no-reply-adres van `jeroen-zzx`
(`git config user.email`, alleen lokaal voor deze repo), niet het werkmailadres.

**Waarom:** commits op een publieke repo maken het e-mailadres publiek.

---

## D-005 Toegang van Claude Code tot de fork

*Datum: 2026-12-04*

**Besluit:** Claude Code pusht met een eigen SSH deploy key die alleen voor deze fork geldt
(schrijfrecht). De geheime sleutel staat in `~/.ssh/ipixel_fork_deploy` op de Mac, buiten
OneDrive. De repo gebruikt hem via `git config core.sshCommand`. PR's naar upstream maakt
Jeroen zelf op GitHub; Claude bereidt titel en beschrijving voor.

**Intrekken:** verwijder de key onder *Settings → Deploy keys* van de fork.
