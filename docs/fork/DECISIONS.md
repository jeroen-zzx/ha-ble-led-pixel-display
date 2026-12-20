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

---

## D-006 Mirror en span in één branch

*Datum: 2026-12-04*

**Besluit:** stap 2 (mirror) en stap 3 (span) zitten samen in `feature/panel-group`.

**Waarom:** ze delen de config flow, de groepsentiteiten en de manier waarop acties naar de
leden gaan. Los zou stap 2 een config-optie "modus" krijgen met maar één keuze.

**Hoe:** een groep is een eigen config entry (`entry_type: group`). Mirror stuurt elke actie naar
de Display-entiteit van elk lid. Span rendert eerst op het hele canvas, knipt in stukken en
stuurt die tegelijk (`group_span.py`). Acties die het paneel zelf tekent (presets, scorebord,
timers, emoji) kunnen niet spannen en geven een duidelijke fout.

---

## D-007 Tekeningen als PNG-bestanden

*Datum: 2026-12-04*

**Besluit:** opgeslagen tekeningen zijn PNG's in `<config>/ble_led_pixel/drawings/`, niet in
een HA-`Store`.

**Waarom:** een bestand kun je ook buiten de kaart gebruiken (`send_image_file`, back-up,
zelf neerzetten). Buiten `www/`, zodat ze niet zonder login op te halen zijn. Opslaan en
verwijderen mag alleen een beheerder; bekijken mag iedere ingelogde gebruiker.

---

## D-008 Carrousel via de bestaande acties

*Datum: 2026-12-04*

**Besluit:** een scherm in de carrousel is gewoon een actie (`send_layout`, `send_text`,
`show_drawing`, ...) met data en een duur, en de carrousel roept die actie aan op de
Display-entiteit, zoals een automation zou doen. Instellen gaat via acties
(`set_carousel`, `carousel_add_screen`), die in de app met de actie-editor te gebruiken zijn.

**Waarom:** geen tweede "app"-systeem naast de acties. Panelen en groepen werken vanzelf
hetzelfde, en elke actie houdt zijn eigen controles. Een options flow met lijsten van
schermen is in HA erg onhandig; een beheerkaart kan later.

**Gevolg:** tekstschermen gaan rechtstreeks naar de Display (ook als Auto Update uit staat).
Meldingen worden niet bewaard over een herstart, schermen wel.

---

## D-009 Versienummer van de fork

*Datum: 2026-12-04*

**Besluit:** `fork-main` heeft versie `2.6.0-fork.N` (nu `.5`) in `manifest.json`. De feature-branches
laten de versie ongemoeid; die bepaalt upstream bij een release.

**Waarom:** de kaarten worden geladen met `?v=<versie>`, dus een nieuwe versie zorgt dat de
browser de nieuwe JS haalt. Het achtervoegsel maakt duidelijk dat het geen upstream-release is.

---

## D-010 Indeling van een groep als modus

*Datum: 2026-12-04*

**Besluit:** boven elkaar en 2×2 zijn extra modi (`span_vertical`, `span_grid`) naast
`span_horizontal`, geen aparte instelling "richting". Links/rechts omwisselen gebeurt in de
volgordestap; een paneel dat ondersteboven hangt draai je met zijn eigen Orientation-select.

**Waarom:** één keuze in de config flow in plaats van twee die samen moeten kloppen. Bestaande
groepen (`span_horizontal`) blijven ongewijzigd werken. Een raster is alleen 2×2 met vier
gelijke panelen; andere rasters kunnen later met dezelfde `layout_boxes()`.

**Uitgesloten:** spiegelen (beeld omkeren) per paneel; dat is iets anders dan de volgorde, en
de Orientation-select van het paneel dekt de praktijk (ondersteboven hangen).

---

## D-011 Beheerpagina in de zijbalk in plaats van een dashboard

*Datum: 2026-12-04*

**Besluit:** de integratie registreert zelf een pagina "LED Panels" in de zijbalk
(`panel_custom`, alleen voor beheerders) zodra er een paneel of groep is. Er wordt geen
dashboard aangemaakt.

**Waarom:** een dashboard dat de integratie aanmaakt is van de gebruiker: als die het aanpast,
kunnen we het niet meer bijwerken, en bij elk nieuw paneel zou het opnieuw moeten. Een eigen
pagina toont altijd alle panelen en groepen, en kan de carrousel bewerken zonder YAML.
De bestaande kaarten blijven beschikbaar voor eigen dashboards.

**Hoe:** de pagina haalt de lijst uit `GET /api/ble_led_pixel/overview` (alleen beheerders) en
wijzigt alles via de bestaande entiteiten en acties. Ze verdwijnt als het laatste paneel weg is.

## D-012 Wekker als vastgepind carrouselscherm; schermen uit formulieren

*Datum: 2026-12-04*

**Besluit:** de wekker (rood/groen voor een kinderkamer) is geen eigen weergavelaag maar zet
een scherm *vast* op de carrousel. Een vastgepind scherm gaat voor op schermen en gewone
meldingen; alleen een kritieke melding mag ertussen. Een kleur die met de hand is gezet geldt
tot het volgende moment waarop het schema iets verandert.

Carrouselschermen die op de pagina gemaakt worden blijven gewone schermen (een actie met
gegevens en `show_if`). De pagina maakt ze uit een formulier (sensor, energie, weer, agenda,
klok, tekst, tekening, foto) en bewaart dat formulier als `widget` bij het scherm.

**Waarom:** de carrousel bepaalt al wat er op het scherm staat; een tweede baas daarnaast zou
elkaar overschrijven. Met vastpinnen blijft er één plek die kiest. Een handmatige kleur die
"tot morgen" duurt is precies wat nodig is om het een kind te leren, zonder dat de volgende
ochtend misgaat. Schermen als gewone acties houden de backend eenvoudig en werken ook vanuit
YAML en automatiseringen; het opgeslagen formulier maakt opnieuw bewerken mogelijk zonder dat
de backend widgets hoeft te kennen.

**Hoe:** `wakelight.py` kijkt elke 20 seconden naar het schema en roept `carousel.pin()` /
`unpin()` aan; actie `set_wake_light`. De pagina gebruikt `ha-entity-picker` als HA die al
geladen heeft, anders een eigen zoeklijst gefilterd op domein.

## D-013 Wekkereffecten als reeks afbeeldingen vanuit HA

*Datum: 2026-12-08*

**Besluit:** het rustig aangaan van de wekker tekent Home Assistant zelf: elke stap is een
afbeelding (PNG) die via `send_image_data` vastgepind wordt op de carrousel. Hoogstens één
afbeelding per 3 seconden en hoogstens 60 stappen. Het begin van een fase komt uit het schema
(de rood- of groentijd), niet uit het moment van starten; alleen een met de hand gekozen kleur
begint op dat moment. Daarnaast een *kleursterkte* die de RGB-waarden zelf dimt.

**Waarom:** het paneel kent geen eigen animatie die langzaam vult, en een GIF van tien minuten
zou groot worden en bij een herstart opnieuw beginnen. Losse afbeeldingen zijn klein (64×16)
en de 3 seconden houden Bluetooth rustig. Omdat het begin uit het schema komt, gaat een effect
na een herstart van HA verder waar het was in plaats van opnieuw donker te worden. De laagste
helderheid van het paneel geeft nog veel licht; alleen de kleur dimmen gaat lager.

**Hoe:** `wake_effects.py` geeft elke pixel een plek in de volgorde (0 = eerst, 1 = laatst) en
rekent `niveau = clamp(p·(s+1) − rank·s, 0, 1)` met een zachte rand van één pixel. De pagina
heeft dezelfde formule in `wakeLevel` voor de bewegende voorbeeldjes; houd die twee gelijk
(test op `sparkleRank`: (5,3) → 0,2976).

## D-014 Fotoalbum: opgeslagen pixelart en een scherm dat om de beurt toont

*Datum: 2026-12-08*

**Besluit:** een foto voor het album wordt één keer omgezet naar pixelart op de maat van het
scherm en opgeslagen bij de tekeningen (`<config>/ble_led_pixel/drawings/`). Een album is één
carrouselscherm (`show_drawing`) met een lijst `rotate`: elke keer dat het scherm aan de beurt
is, komt het volgende item over `data` heen.

**Waarom:** opslaan als pixelart maakt een foto herbruikbaar (ander album, los scherm,
automatisering) en hoeft niet elke ronde opnieuw omgezet te worden. Met één albumscherm wisselen
foto's vanzelf af met informatieschermen (foto 1, info, foto 2, info) zonder dat het
informatiescherm tussen elke foto herhaald hoeft te worden. `rotate` is algemeen, dus het werkt
ook voor andere acties.

**Hoe:** de pagina verkleint de foto in de browser, stuurt hem met het gekozen kader naar
`/api/ble_led_pixel/pixelart` en slaat het resultaat op via `/api/ble_led_pixel/drawings`.
Welke beurt aan de beurt is, onthoudt de carrousel alleen in het geheugen; na een herstart
begint het album weer bij de eerste foto.

## D-015 Overgangen als GIF; kleurthema als plaatshouders

*Datum: 2026-12-08*

**Besluit:** een overgang tussen carrouselschermen is één GIF: twaalf frames van 80 ms van het
oude naar het nieuwe beeld, daarna het nieuwe beeld met een frametijd van 10 minuten. Home
Assistant maakt die GIF; het paneel speelt hem zelf af. Alleen stilstaande beelden krijgen een
overgang. De carrousel geeft de overgang door via een contextvariabele; `_make_image_plan`
(waar elk beeld langskomt) maakt er dan de GIF van, met het vorige beeld uit de preview.

Een kleurthema heeft vier rollen (tekst, iconen, achtergrond, accent). Schermdata mag `"@text"`,
`"@icon"`, `"@background"` en `"@accent"` bevatten; de carrousel vult de themakleuren in vlak
voor het tonen.

**Waarom:** elk tussenbeeld los versturen kost per beeld een Bluetooth-overdracht; dat wordt
schokkerig en traag. Een GIF van ~5 KB kost op test1 1,4 s (een PNG 0,13 s), één keer per scherm.
Via de contextvariabele hoeft geen van de vijftien weergave-acties en de groepen (mirror en
span) iets te weten van overgangen: elk paneel maakt zijn eigen overgang van zijn eigen vorige
beeld. Scrollende tekst is al een GIF die herhaalt; een overgang ervoor zou elke herhaling
opnieuw spelen, dus die verschijnt gewoon. Met plaatshouders verkleurt een nieuw thema alle
schermen in één keer, zonder ze opnieuw op te slaan; schermen met een eigen kleur blijven zo.

**Hoe:** `transitions.pixel()` en de JS-versie `transitionPixel` rekenen hetzelfde (test met
vingerafdrukken in `test_transitions.py`). Nog onbekend: of de firmware de lange laatste
frametijd respecteert; anders speelt de overgang na korte tijd opnieuw.

## D-016 Helderheid opbouwen in de wekker; diertjes als GIF over het huidige beeld

*Datum: 2026-12-17*

**Besluit:** de wekker kan de helderheid van het paneel stap voor stap laten oplopen: vanaf een
starttijd, in een aantal minuten, van een percentage naar een ander, of andersom (van licht naar
donker, en dan uit). Het hoort bij de wekker (dezelfde dagen), maar staat los van de kleuren.
De wekker kijkt nu elke 5 seconden in plaats van 20.

Diertjes (`walkers.py`) lopen af en toe over het paneel: op een willekeurig moment elke *min* tot
*max* minuten, alleen tussen twee tijden op gekozen dagen. Een wandeling is één GIF: het huidige
beeld met het diertje erop, 2 pixels per frame van 70 ms, en als laatste frame het beeld zelf
voor 10 minuten. De dieren zijn eigen pixeltekeningen (16 pixels hoog). Een opgeslagen tekening
kan meelopen: de verlichte pixels zijn de figuur, zwart is doorzichtig. Alleen voor losse
panelen, niet voor groepen.

**Waarom:** het paneel kent één helderheid (1–100); die per stap zetten is één klein
Bluetooth-bericht, veel lichter dan steeds een nieuw beeld. Een wandeling als GIF kost één
overdracht (~17 KB) in plaats van veertig losse beelden, net als de overgangen (D-015). De
wandeling wordt overgeslagen als er geen stilstaand beeld is om overheen te lopen (tekst die het
paneel zelf tekent), als het paneel uit staat en zolang de wekker nog aan het vullen is (elke
nieuwe stap van de wekker zou de wandeling afbreken). `send_image_bytes` kreeg `shown_as`: de
preview onthoudt het stilstaande beeld, niet de wandeling, zodat de volgende wandeling en
overgang van het juiste beeld uitgaan.

**Hoe:** een frame dat alleen het beeld laat zien (de doorzichtige rand van de figuur) wordt
weggelaten; de GIF-schrijver van Pillow zou het anders samenvoegen met het vastgehouden laatste
frame. De pagina toont de dieren met dezelfde tekeningen, die het overzicht meestuurt.

**Bevinding op het paneel (2026-12-17):** de firmware tekent alleen hele frames en gebruikt
alleen de eerste (globale) kleurtabel van een GIF. Pillow schrijft standaard per frame alleen
het gewijzigde deel en per frame een eigen kleurtabel. `transitions.save_gif` maakt daarom één
palet van alle frames samen, geeft dat aan Pillow mee en schrijft met `disposal=2` (hele
frames). Tijdens een wandeling gaan de andere ledjes standaard uit; het beeld komt daarna terug.
pypixelcolor codeert elke GIF zelf opnieuw (per frame een eigen palet); daarom gaan wandelingen
en overgangen met `as_is` byte voor byte naar het paneel, via pypixelcolors `_build_send_plan`.
Sinds fork.17 schrijft `gif.py` alle animaties (ook lopende tekst en groepsstukken); `as_is`
geldt alleen voor een GIF op de maat van het paneel, anders schaalt pypixelcolor hem nog.

**Pagina-indeling (2026-12-17):** per paneel tabbladen in plaats van één lange pagina, op
verzoek van de gebruiker. Algemene zaken (draaiing/indeling, stijl en thema) onder
Instellingen. Een onderdeel dat uit staat toont alleen zijn schakelaar. *Wat hij doet* staat
naast elk tabblad (op de telefoon alleen bij Bediening), zodat je snel ziet wat een paneel
uit zichzelf doet.


## D-017 Weekschema in lagen; eigen figuurtjes; pagina voor iedereen

**Wat (2026-12-20):** per paneel of groep een weekschema (`schedule.py`) met vier lagen: niet
storen, carrousel, diertjes (met hoe vaak) en helderheid. Elk blok heeft eigen dagen en een
begin- en eindtijd; eindigt het vóór het begin, dan loopt het door na middernacht (en hoort het
bij de dag waarop het begint). Gekozen uit twee schetsen (optie B: rijen per laag plus een
uitkomstregel) door de gebruiker.

**Regels, zoals de gebruiker ze gaf:**
- Niets mag over niet storen heen; de pagina en de backend weigeren zo'n blok, met uitleg, en
  arceren die tijden in de andere rijen. Twee blokken van dezelfde laag mogen ook niet
  overlappen (welke zou gelden?).
- Tijdens niet storen is het paneel echt uit en gaat niets aan: elke 10 s zet het schema paneel
  en carrousel weer uit als iets ze aanzette.
- Buiten carrousel- en diertjesblokken is het paneel uit, maar wie zelf iets aanzet houdt dat
  tot de volgende wissel (het schema handelt alleen bij een verandering).
- Diertjes en helderheid mogen met alles samenvallen; carrousel en diertjes ook met elkaar.
- De wekker (kleur én helderheid opbouwen) zit niet in het schema maar staat er alleen-lezen in
  en gaat altijd voor, ook tijdens niet storen. Daarna zet het schema alles opnieuw, ook de
  helderheid van een blok dat die tijd dekt.
- Het schema staat standaard uit (stabiliteit): eerst invullen, dan aanzetten. Aan zetten (en
  een herstart van HA) zet alles meteen goed.
- Met het schema aan bepalen de diertjesblokken wanneer en hoe vaak; de diertjeskaart verwijst
  dan naar het schema en houdt alleen welke dieren, tekeningen en figuurtjes, en het beeld
  erachter.

**Hoe vaak:** `count` wandelingen per tijdvak van min tot max minuten, gelijkmatig: de pauze is
willekeurig(min, max) × 60 / count. De volgende wandeling wacht altijd tot de vorige voorbij is
(oversteektijd plus 1 s); de gebruiker vond die ondergrens goed.

**Eigen figuurtjes** (`figures.py`): twee vormen van maximaal 32×32 (de pagina tekent 16×16) en
een beweging (lopen, rennen = dubbele stap, springen met hoogte, vliegen in een golf), als JSON
naast de tekeningen. Gedeeld door alle panelen, net als tekeningen en foto's.

**Pagina voor iedereen:** de gebruiker wil dat zijn vriendin (geen beheerder) de panelen kan
bedienen. De pagina, het overzicht en tekeningen/figuurtjes opslaan en verwijderen zijn niet
meer alleen voor beheerders; namen worden genormaliseerd (geen paden). Groepsindeling
opslaan (laadt de groep opnieuw) blijft voor beheerders. RoomMind Hybrid krijgt hetzelfde in
zijn eigen repo en release.

**Lege achtergrond na de wekker:** als de kleur van de wekker eindigt, onthield de preview de
kleur nog, zodat een diertje met *beeld erachter laten staan* weer over groen liep. Nu stuurt
de wekker zwart, behalve als de carrousel het overneemt.
