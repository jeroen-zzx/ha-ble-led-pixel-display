# Fork jeroen-zzx/ha-ble-led-pixel-display

Deze map hoort alleen bij de fork. Hij beschrijft wat we aan
[sphings79/ha-ble-led-pixel-display](https://github.com/sphings79/ha-ble-led-pixel-display)
toevoegen, waarom, en hoe we werken. Alles wat we upstream willen indienen, krijgt
daarnaast documentatie in de stijl van het project zelf (README, CHANGELOG, `services.yaml`,
vertalingen): in het Engels, op de feature-branch.

## Documenten

| Bestand | Inhoud |
|---|---|
| [ROADMAP.md](ROADMAP.md) | De features en stappen, met status en de branch per stap |
| [INSTALL.md](INSTALL.md) | De fork-versie in Home Assistant installeren en wat je dan kunt testen |
| [DECISIONS.md](DECISIONS.md) | Beslislog: wat we kozen, waarom, en welke alternatieven er waren |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Ontwikkelomgeving, tests, testen op echte hardware, git-remotes |
| [HARDWARE.md](HARDWARE.md) | De panelen waarmee we testen en wat we er van weten |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Hoe de bestaande integratie in elkaar zit, voor zover relevant voor onze features |

## Branchmodel (kort)

```
upstream/main ──► main            (gelijk aan upstream, hier committen we niet)
                   │
                   ├─► feature/<naam>   (één afgeronde stap = één PR naar upstream)
                   │
fork-main ◄────────┘  (main + docs/fork + gemergede features: wat wij zelf draaien)
```

Details en de redenering staan in [DECISIONS.md](DECISIONS.md#d-002-branchmodel).
