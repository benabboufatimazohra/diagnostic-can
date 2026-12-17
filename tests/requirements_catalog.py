"""
requirements_catalog.py : le cahier des charges, en un seul endroit.

Chaque exigence a un identifiant unique, un texte et un critère de
validation. Les tests de tests/test_requirements.py s'y rattachent avec
le marqueur @pytest.mark.requirement("REQ-xx"), et le rapport de test
s'en sert pour construire la matrice de traçabilité.
"""

REQUIREMENTS = {
    "REQ-01": ("L'ECU répond au service 01, PID 0x0D (vitesse).",
               "Réponse 41 0D sur l'ID 0x7E8 en moins de 100 ms, valeur correcte."),
    "REQ-02": ("L'ECU répond au PID 0x0C (régime moteur).",
               "Valeur décodée = ((A×256)+B)/4, égale au régime simulé."),
    "REQ-03": ("L'ECU répond au PID 0x05 (température du liquide).",
               "Valeur décodée = A − 40 °C, égale à la température simulée."),
    "REQ-04": ("Au-dessus de 110 °C, l'ECU enregistre le DTC P0217 et allume le MIL.",
               "À 115 °C : DTC stocké et MIL allumé. À 110 °C : ni DTC ni MIL."),
    "REQ-05": ("Le service 03 renvoie les DTC stockés.",
               "Réponse 43 01 02 17 quand seul P0217 est présent."),
    "REQ-06": ("Le service 04 efface les DTC et éteint le MIL.",
               "Réponse 44, puis le service 03 ne renvoie aucun DTC."),
    "REQ-07": ("Un PID non supporté est ignoré (SAE J1979).",
               "Aucune réponse dans un délai de 200 ms."),
}
