# IgnitiusKebab (VR)

Mini-projekt VR w Unreal Engine (chodzenie po korytarzu z kolizjami + proste interaktywne rekwizyty).

## Wymagania

- **Unreal Engine 5.8** — wymagany dla głównego projektu (`IgnitiusKebab 5.8`).
- **Git LFS** (włączony w `.gitattributes` dla `*.bin`).

## Struktura repozytorium

```text
IgnitiusKebab/
├── IgnitiusKebab 5.8/   # GŁÓWNY PROJEKT (UE 5.8, OpenXR)
├── IgnitiusKebab/       # Stara kopia projektu na UE 5.6 (archiwum)
├── ignitius kebab VR/   # Pliki źródłowe modeli 3D (.bbmodel, .obj, tekstury)
└── temp/                # Lokalny katalog roboczy (ignorowany przez git)
```

## Co znajduje się w `IgnitiusKebab 5.8`

Projekt bazuje na standardowym `VRTemplate` z kilkoma własnymi dodatkami:

- **`Content/VRTemplate/Blueprints/VRPawn`** — pawn oparty na `Character` (`CapsuleComponent` + `CharacterMovement`) z płynnym ruchem i obrotem (`MoveX`, `MoveY`, `Turn`), teleportem i chwytaniem.
- **`Content/VRTemplate/Input/IMC_Default`** — mapowanie wejść (Oculus Touch + opcjonalny fallback klawiaturowy).
- **`Content/kasa/Kasa`** — interaktywna kasa fiskalna (dotknięcie guzika wysuwa/wsuwa szufladę).
- **`Content/Radio/Radio`** — interaktywne radio (przycisk `Power` + audio).
- **Mapy:**
  - `Content/Corridor/Maps/CorridorMap` — docelowa mapa korytarza.
  - `Content/VRTemplate/Maps/Demo` — mapa testowa z kasą i radiem.
  - `Content/VRTemplate/Maps/VRTemplateMap` — domyślna mapa z szablonu UE.