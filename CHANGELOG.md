# Journal d'avancement

Chaque étape du projet est notée ici, de la plus récente à la plus ancienne.

## 2026-12-17 : Intégration continue ✅

- `.github/workflows/tests.yml` : GitHub Actions lance les 96 tests et le rapport de validation à chaque push, sur Linux et Windows, avec Python 3.12 et la dernière version stable. La matrice s'affiche dans le résumé, et le rapport HTML + JUnit XML est téléchargeable.
- `.gitlab-ci.yml` : la même chose sur GitLab CI (Python 3.13), avec les résultats dans l'onglet « Tests ».
- Les deux pipelines vérifient que `docs/traceability.md` est à jour (`git diff --exit-code`).
- Badges GitHub et GitLab dans le README.
- `reportlab` est déplacé dans `requirements-docs.txt` : les tests n'en ont pas besoin, l'installation de la CI est plus rapide.
- Vérifié en local : installation neuve avec Python 3.14, 96 tests réussis, matrice à jour.
- Fiche PDF de l'intégration continue.
- Travail fait sur la branche `feature/ci`.

**Prochaine étape :** la phase 2 (HIL), avec le câblage du bus CAN entre les deux ESP32 et le firmware de l'ECU.

## 2026-12-17 : Phase 1 terminée, 7/7 exigences validées ✅

- `tests/test_requirements.py` : 17 tests de validation en « boîte noire » (seulement par le bus CAN et l'outil de diagnostic), chacun relié à une exigence par le marqueur `@pytest.mark.requirement("REQ-xx")`.
- `tests/requirements_catalog.py` : le cahier des charges (texte et critère de chaque exigence) en un seul endroit.
- `tests/requirement_report.py` : plugin pytest activé par `python -m pytest --rapport`. Il produit la matrice de traçabilité `docs/traceability.md` et le rapport de test `reports/rapport_exigences.html`.
- Protections : `--strict-markers` (nom de marqueur mal écrit) et refus d'un identifiant d'exigence inconnu.
- Vérifié : un défaut introduit exprès dans l'ECU (`>=` au lieu de `>`) fait passer REQ-04 en ÉCHEC dans le rapport et dans la matrice.
- Au total : 96 tests réussis.
- Fiches PDF des tests de validation et du rapport.
- Travail fait sur la branche `feature/requirements-validation`.

**Prochaine étape :** la phase 2 (HIL), avec le câblage du bus CAN entre les deux ESP32 et le firmware de l'ECU.

## 2026-12-17 : Phase 1, outil de diagnostic ✅

- `src/diag_tester.py` : classe `DiagTester`. Elle envoie une requête, attend jusqu'à 200 ms et garde seulement la trame qui répond à cette requête (bon ID, bon service, bon PID). Elle mesure aussi le temps de réponse.
- Fonctions `read_speed()`, `read_rpm()`, `read_coolant_temp()`, `read_dtcs()`, `clear_dtcs()`, et l'erreur `NoResponseError` quand l'ECU ne répond pas.
- Ligne de commande : menu interactif, `--demo`, `-v`, et `--interface` / `--channel` pour brancher un vrai bus CAN en phase 2.
- `tests/test_diag_tester.py` : 13 tests, dont un faux bus (`FakeBus`) pour vérifier le tri des trames. Au total : 79 tests réussis.
- `tests/conftest.py` : fixture `bench` partagée entre les tests de l'ECU et ceux de l'outil.
- Fiches PDF de l'outil et de ses tests.
- Travail fait sur la branche `feature/diag-tester`.

**Prochaine étape :** les tests d'exigences REQ-01 à REQ-07, avec le rapport de test et la matrice de traçabilité.

## 2026-12-17 : Phase 1, ECU moteur simulé ✅

- `src/ecu_simulator.py` : classe `EngineEcu`, qui écoute le bus CAN virtuel (python-can, `can.Notifier`) et répond aux services 01, 03 et 04.
- Surveillance de surchauffe : au-dessus de 110 °C, DTC P0217 stocké et voyant MIL allumé (REQ-04).
- Démonstration : `python src/ecu_simulator.py`.
- `tests/test_ecu_simulator.py` : 21 tests (17 sur la logique seule, 4 sur le bus virtuel, dont le temps de réponse < 100 ms). Au total : 66 tests réussis.
- Bug corrigé pendant le développement : récursion infinie à l'arrêt, causée par l'héritage de `can.Listener`.
- Fiches PDF de l'ECU et de ses tests. Les PDF sont maintenant générés de façon identique à chaque fois.
- Travail fait sur la branche `feature/ecu-simulator`.

**Prochaine étape :** l'outil de diagnostic (`diag_tester.py`).

## 2026-12-16 : Phase 1, protocole OBD-II ✅

- `src/obd_protocol.py` : construction et lecture des trames OBD-II (services 01, 03, 04), formules des PIDs 0x0D, 0x0C, 0x05, codage des DTC.
- `tests/test_obd_protocol.py` : 45 tests unitaires pytest, tous réussis.
- Environnement Python : `requirements.txt` (python-can, pytest, reportlab) et `pyproject.toml`.
- Une fiche PDF par fichier de code dans `docs/fiches/`.
- Travail fait sur la branche `feature/obd-protocol`.

**Prochaine étape :** l'ECU moteur simulé (`ecu_simulator.py`) sur un bus CAN virtuel.

## 2026-11-29 : Lancement du projet 🚧

- Recherches sur le bus CAN, le diagnostic OBD-II et les normes automobiles (ISO 11898, ISO 15765, SAE J1979, ISO 14229, ISO 26262, ASPICE).
- Rédaction du cahier des charges : 7 exigences, de REQ-01 à REQ-07.
- Fiche projet en PDF : concept, vocabulaire, normes, cahier des charges.
- Choix du plan en deux phases : SIL (simulation Python), puis HIL (2 ESP32 sur un vrai bus CAN).
- Matériel commandé : 2 transceivers SN65HVD230, résistances de 120 Ω, fils.
- Création du dépôt Git.

**Prochaine étape :** phase 1, le protocole OBD-II et l'ECU simulé en Python.
