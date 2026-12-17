# Journal d'avancement

Chaque étape du projet est notée ici, de la plus récente à la plus ancienne.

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
