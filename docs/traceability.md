# Matrice de traçabilité

> Générée automatiquement par `python -m pytest --rapport`. Ne pas modifier à la main.
> Chaque exigence du cahier des charges est reliée aux tests qui la vérifient, et à leur résultat.

**Bilan : 7/7 exigences validées** · 17 tests de validation : 17 réussis, 0 en échec.

| Exigence | Description | Critère de validation | Tests (`tests/test_requirements.py`) | Résultat |
|---|---|---|---|---|
| REQ-01 | L'ECU répond au service 01, PID 0x0D (vitesse). | Réponse 41 0D sur l'ID 0x7E8 en moins de 100 ms, valeur correcte. | `test_req01_vitesse_en_moins_de_100_ms` (3/3) | ✅ VALIDÉE |
| REQ-02 | L'ECU répond au PID 0x0C (régime moteur). | Valeur décodée = ((A×256)+B)/4, égale au régime simulé. | `test_req02_regime_moteur` (4/4) | ✅ VALIDÉE |
| REQ-03 | L'ECU répond au PID 0x05 (température du liquide). | Valeur décodée = A − 40 °C, égale à la température simulée. | `test_req03_temperature_liquide` (3/3) | ✅ VALIDÉE |
| REQ-04 | Au-dessus de 110 °C, l'ECU enregistre le DTC P0217 et allume le MIL. | À 115 °C : DTC stocké et MIL allumé. À 110 °C : ni DTC ni MIL. | `test_req04_surchauffe_a_115_degres` (1/1)<br>`test_req04_pas_de_surchauffe_a_110_degres` (1/1) | ✅ VALIDÉE |
| REQ-05 | Le service 03 renvoie les DTC stockés. | Réponse 43 01 02 17 quand seul P0217 est présent. | `test_req05_service_03_renvoie_43_01_02_17` (1/1) | ✅ VALIDÉE |
| REQ-06 | Le service 04 efface les DTC et éteint le MIL. | Réponse 44, puis le service 03 ne renvoie aucun DTC. | `test_req06_service_04_efface_dtc_et_mil` (1/1) | ✅ VALIDÉE |
| REQ-07 | Un PID non supporté est ignoré (SAE J1979). | Aucune réponse dans un délai de 200 ms. | `test_req07_pid_non_supporte_aucune_reponse` (3/3) | ✅ VALIDÉE |

Niveau de test : **SIL** (Software-in-the-Loop), ECU simulé sur bus CAN virtuel.
