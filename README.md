# Simulateur de diagnostic OBD-II sur bus CAN, avec validation automatisée

[![Tests](https://github.com/benabboufatimazohra/diagnostic-can/actions/workflows/tests.yml/badge.svg)](https://github.com/benabboufatimazohra/diagnostic-can/actions/workflows/tests.yml)
[![pipeline GitLab](https://gitlab.com/benabboufatimazahra911/diagnostic-can/badges/main/pipeline.svg)](https://gitlab.com/benabboufatimazahra911/diagnostic-can/-/pipelines)

> 🚧 **Projet en cours, pas encore terminé.** Phase 1 (simulation) : **terminée ✅, 7/7 exigences validées** · Phase 2 (matériel ESP32) : à venir, matériel commandé.
> L'avancement est mis à jour à chaque étape (voir [Avancement](#avancement) et [CHANGELOG.md](CHANGELOG.md)).

Ce projet reproduit le **diagnostic embarqué d'une voiture**. Un calculateur moteur (ECU) répond aux requêtes **OBD-II** d'un outil de diagnostic, comme la « valise » d'un garagiste, sur un **bus CAN**. Un **banc de tests automatisés** vérifie que l'ECU respecte son cahier des charges, comme le fait un ingénieur validation chez un constructeur ou un équipementier.

Le projet avance en deux phases :

| Phase | Description | Statut |
|---|---|---|
| **1. SIL** *(Software-in-the-Loop)* | ECU et outil de diagnostic simulés en Python sur un bus CAN virtuel (`python-can`) | ✅ Terminée : 7/7 exigences validées |
| **2. HIL** *(Hardware-in-the-Loop)* | ECU embarqué sur un **ESP32** relié par un **vrai bus CAN** à un second ESP32 (outil de diagnostic), piloté par le même banc de tests | ⏳ À faire, matériel commandé |

---

## Architecture

```
 Phase 1 : SIL (tout sur le PC)

  ┌────────────────────┐   requête ID 0x7DF    ┌──────────────┐   02 01 0D      ┌───────────────────┐
  │ Outil de diagnostic│ ────────────────────▶ │ Bus CAN      │ ──────────────▶ │ ECU moteur simulé │
  │ diag_tester.py     │ ◀──────────────────── │ virtuel      │ ◀────────────── │ ecu_simulator.py  │
  └────────────────────┘   réponse ID 0x7E8    └──────────────┘   03 41 0D 32   └───────────────────┘
            ▲                                                       (= 50 km/h)
            │  pytest : tests/test_requirements.py (REQ-01 … REQ-07)

 Phase 2 : HIL (vrai matériel)

  PC (pytest) ──USB──▶ ESP32 n°2 (outil diag) ══ CAN-H / CAN-L ══ ESP32 n°1 (ECU moteur)
                          + SN65HVD230                               + SN65HVD230
                                                                     + potentiomètre / DHT11 (température)
                                                                     + LED (voyant MIL) + buzzer
```

## Exemple de trame de diagnostic

| Octet | Requête « vitesse ? » (ID `0x7DF`) | Réponse ECU (ID `0x7E8`) |
|---|---|---|
| 0 | `02` : 2 octets utiles (en-tête ISO-TP) | `03` : 3 octets utiles |
| 1 | `01` : service 01, données temps réel | `41` : réponse positive (service + 0x40) |
| 2 | `0D` : PID vitesse véhicule | `0D` : rappel du PID |
| 3 | — | `32` : 0x32 = **50 km/h** |

## Cahier des charges

| ID | Exigence | Critère de validation | SIL (phase 1) | HIL (phase 2) |
|---|---|---|---|---|
| REQ-01 | L'ECU répond au service 01, PID 0x0D (vitesse) | Réponse `41 0D` sur `0x7E8` en moins de 100 ms, valeur correcte | ✅ | ⏳ |
| REQ-02 | L'ECU répond au PID 0x0C (régime moteur) | Valeur = ((A×256)+B)/4 | ✅ | ⏳ |
| REQ-03 | L'ECU répond au PID 0x05 (température liquide) | Valeur = A − 40 °C | ✅ | ⏳ |
| REQ-04 | Au-dessus de 110 °C, l'ECU enregistre le DTC **P0217** et allume le MIL | À 115 °C : DTC stocké et MIL allumé | ✅ | ⏳ |
| REQ-05 | Le service 03 renvoie les DTC stockés | Réponse `43 01 02 17` | ✅ | ⏳ |
| REQ-06 | Le service 04 efface les DTC et éteint le MIL | Réponse `44`, puis aucun DTC | ✅ | ⏳ |
| REQ-07 | Un PID non supporté est ignoré (SAE J1979) | Aucune réponse en 200 ms | ✅ | ⏳ |

Le détail (concept, vocabulaire, normes) est dans la fiche projet : [docs/Fiche_Projet_Diagnostic_CAN.pdf](docs/Fiche_Projet_Diagnostic_CAN.pdf).

## Validation : rapport de test et matrice de traçabilité

Chaque exigence est vérifiée par des tests de validation (`tests/test_requirements.py`), reliés à elle par le marqueur `@pytest.mark.requirement("REQ-xx")`. Une seule commande lance tous les tests et produit les preuves :

```powershell
python -m pytest --rapport
```

- **[docs/traceability.md](docs/traceability.md)** : la matrice de traçabilité, exigence ↔ tests ↔ résultat (versionnée).
- **`reports/rapport_exigences.html`** : le rapport de test détaillé, avec la date, l'environnement, la durée et les messages d'erreur (généré sur ta machine, non versionné).

## Intégration continue

À chaque `git push`, les 96 tests et le rapport de validation sont relancés automatiquement sur des machines neuves :

- **GitHub Actions** ([.github/workflows/tests.yml](.github/workflows/tests.yml)) : Linux et Windows, Python 3.12 et dernière version stable (4 exécutions). Le résumé de chaque exécution affiche la matrice de traçabilité, et le rapport HTML + JUnit XML est téléchargeable.
- **GitLab CI** ([.gitlab-ci.yml](.gitlab-ci.yml)) : Linux, Python 3.13. Chaque test apparaît dans l'onglet « Tests » du pipeline.

Les deux vérifient aussi que la matrice versionnée `docs/traceability.md` est à jour.

## Matériel (phase 2)

| Composant | Rôle |
|---|---|
| 2 × ESP32 (contrôleur CAN intégré TWAI) | ECU moteur et outil de diagnostic |
| 2 × transceiver CAN SN65HVD230 (3,3 V) | Interface physique CAN-H / CAN-L (ISO 11898-2) |
| 2 × résistance 120 Ω | Terminaisons du bus (souvent déjà sur les modules) |
| Potentiomètre 10 kΩ + DHT11 | Capteur de température moteur (simulé et réel) |
| LED + 220 Ω, buzzer | Voyant moteur (MIL) et alerte de surchauffe |
| Breadboard, fils, 2 câbles USB | Câblage et alimentation |

## Normes de référence

| Norme | Sujet | Utilisation dans le projet |
|---|---|---|
| **ISO 11898** | Bus CAN (liaison de données et couche physique) | Trames, arbitrage, transceivers |
| **ISO 15765** | Diagnostic sur CAN, ISO-TP (partie 2), OBD sur CAN (partie 4) | IDs 0x7DF / 0x7E8, en-tête, padding |
| **SAE J1979 / ISO 15031** | Services et PIDs OBD-II, codes défauts | Services 01, 03, 04 |
| **ISO 14229 (UDS)** | Diagnostic constructeur | Évolution prévue |
| **ISO 26262 / ASPICE** | Sécurité fonctionnelle, processus logiciel | Démarche : exigences, tests, traçabilité |

*Projet d'apprentissage : il applique une démarche inspirée de ces normes. Il ne prétend pas en être conforme ni certifié.*

## Technologies

Python 3 · python-can · pytest · ESP32 (Arduino / ESP-IDF, driver TWAI) · Git

## Installation et lancement des tests (Windows)

Dans un terminal PowerShell ouvert dans le dossier du projet :

```powershell
py -m venv .venv                   # crée un environnement Python isolé
.venv\Scripts\Activate.ps1         # l'active : (.venv) apparaît dans le terminal
pip install -r requirements.txt    # installe python-can et pytest
python -m pytest -v                # lance les tests
```

Pour régénérer les fiches PDF, installe aussi `pip install -r requirements-docs.txt` (reportlab).

Si PowerShell refuse l'activation, lance une fois `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Fiches explicatives du code

Chaque fichier de code a sa fiche PDF (1 à 2 pages), régénérée par `python docs/generer_fiches_code.py` :

| Fichier | Fiche |
|---|---|
| `src/obd_protocol.py` | [docs/fiches/Fiche_obd_protocol.pdf](docs/fiches/Fiche_obd_protocol.pdf) |
| `tests/test_obd_protocol.py` | [docs/fiches/Fiche_test_obd_protocol.pdf](docs/fiches/Fiche_test_obd_protocol.pdf) |
| `src/ecu_simulator.py` | [docs/fiches/Fiche_ecu_simulator.pdf](docs/fiches/Fiche_ecu_simulator.pdf) |
| `tests/test_ecu_simulator.py` | [docs/fiches/Fiche_test_ecu_simulator.pdf](docs/fiches/Fiche_test_ecu_simulator.pdf) |
| `src/diag_tester.py` | [docs/fiches/Fiche_diag_tester.pdf](docs/fiches/Fiche_diag_tester.pdf) |
| `tests/test_diag_tester.py`, `tests/conftest.py` | [docs/fiches/Fiche_test_diag_tester.pdf](docs/fiches/Fiche_test_diag_tester.pdf) |
| `tests/test_requirements.py`, `tests/requirements_catalog.py` | [docs/fiches/Fiche_test_requirements.pdf](docs/fiches/Fiche_test_requirements.pdf) |
| `tests/requirement_report.py` | [docs/fiches/Fiche_rapport_validation.pdf](docs/fiches/Fiche_rapport_validation.pdf) |
| `.github/workflows/tests.yml`, `.gitlab-ci.yml` | [docs/fiches/Fiche_integration_continue.pdf](docs/fiches/Fiche_integration_continue.pdf) |

## Démonstrations

```powershell
python src/diag_tester.py            # outil de diagnostic : menu interactif, avec un ECU simulé
python src/diag_tester.py --demo -v  # scénario automatique, en affichant chaque trame
python src/ecu_simulator.py          # l'ECU seul, interrogé par un mini testeur
```

## Avancement

- [x] Recherches sur le CAN, l'OBD-II et les normes automobiles
- [x] Cahier des charges (7 exigences) et fiche projet
- [x] Choix et commande du matériel
- [x] **Phase 1 (SIL)** : protocole OBD-II en Python (`obd_protocol.py`), 45 tests unitaires
- [x] Phase 1 : ECU moteur simulé (`ecu_simulator.py`), 21 tests unitaires et d'intégration
- [x] Phase 1 : outil de diagnostic (`diag_tester.py`), menu interactif et 13 tests
- [x] Phase 1 : 17 tests de validation REQ-01 à REQ-07, rapport et matrice de traçabilité : **7/7 exigences validées**
- [x] Intégration continue : tests automatiques sur GitHub Actions et GitLab CI à chaque push
- [ ] **Phase 2 (HIL)** : câblage du bus CAN entre les deux ESP32
- [ ] Phase 2 : firmware ECU moteur sur ESP32 n°1
- [ ] Phase 2 : firmware outil de diagnostic sur ESP32 n°2 (passerelle USB ↔ CAN)
- [ ] Phase 2 : exécution des mêmes tests sur le matériel réel
- [ ] Bonus : services UDS (ISO 14229), détection de trames suspectes

## Structure du dépôt

```
diagnostic-can/
├── README.md
├── CHANGELOG.md                 journal d'avancement
├── requirements.txt             dépendances Python (code et tests)
├── requirements-docs.txt        dépendance pour régénérer les PDF (reportlab)
├── pyproject.toml               configuration de pytest
├── .gitlab-ci.yml               intégration continue GitLab
├── .github/workflows/tests.yml  intégration continue GitHub Actions
├── src/
│   ├── obd_protocol.py          protocole OBD-II : trames, formules, codes défauts
│   ├── ecu_simulator.py         ECU moteur simulé sur bus CAN virtuel
│   └── diag_tester.py           outil de diagnostic (menu, démo, utilisé par les tests)
├── tests/
│   ├── conftest.py              fixtures partagées (banc ECU + bus virtuel)
│   ├── test_obd_protocol.py     tests unitaires du protocole (pytest)
│   ├── test_ecu_simulator.py    tests de l'ECU, avec et sans bus CAN
│   ├── test_diag_tester.py      tests de l'outil de diagnostic
│   ├── test_requirements.py     tests de validation REQ-01 à REQ-07
│   ├── requirements_catalog.py  le cahier des charges (exigences et critères)
│   └── requirement_report.py    plugin pytest : rapport et matrice (--rapport)
└── docs/
    ├── Fiche_Projet_Diagnostic_CAN.pdf
    ├── traceability.md          matrice de traçabilité (générée)
    ├── generer_fiche_pdf.py     régénère la fiche projet (reportlab)
    ├── generer_fiches_code.py   régénère les fiches du code
    └── fiches/                  une fiche PDF par fichier de code
```

La structure s'enrichira en phase 2 (`firmware/`).
