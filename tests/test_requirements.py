"""
test_requirements.py : les tests de validation du cahier des charges.

Ici, on teste l'ECU comme le ferait un ingénieur validation : en « boîte
noire », uniquement à travers l'outil de diagnostic, sur le bus CAN.
On ne regarde pas le code de l'ECU. La seule exception est le voyant MIL :
on lit l'attribut mil_on, comme on regarderait la LED en phase 2.

Chaque test porte le marqueur @requirement("REQ-xx") : c'est ce lien qui
permet de construire la matrice de traçabilité (exigence <-> test <-> résultat).

Lancer :              python -m pytest -v tests/test_requirements.py
Avec le rapport :     python -m pytest --rapport
"""

import pytest

import obd_protocol as obd

requirement = pytest.mark.requirement   # raccourci : @requirement("REQ-01")


# ---------------------------------------------------------------------------
# REQ-01 à REQ-03 : lecture des données temps réel (service 01)
# ---------------------------------------------------------------------------

@requirement("REQ-01")
@pytest.mark.parametrize("speed", [0, 50, 255])          # minimum, valeur typique, maximum
def test_req01_vitesse_en_moins_de_100_ms(diag, speed):
    """Réponse 41 0D sur 0x7E8 en moins de 100 ms, valeur correcte."""
    ecu, tester = diag
    ecu.set_speed(speed)
    assert tester.read_speed() == speed       # l'outil n'accepte que 41 0D venant de 0x7E8
    assert tester.last_response_ms < 100


@requirement("REQ-02")
@pytest.mark.parametrize("rpm", [0, 800, 3000, 16383.75])  # 16383,75 = valeur maximale
def test_req02_regime_moteur(diag, rpm):
    """Valeur décodée = ((A×256)+B)/4, égale au régime simulé."""
    ecu, tester = diag
    ecu.set_rpm(rpm)
    assert tester.read_rpm() == rpm


@requirement("REQ-03")
@pytest.mark.parametrize("temp", [-40, 90, 215])          # minimum, valeur typique, maximum
def test_req03_temperature_liquide(diag, temp):
    """Valeur décodée = A − 40 °C, égale à la température simulée."""
    ecu, tester = diag
    ecu.set_coolant_temp(temp)
    assert tester.read_coolant_temp() == temp


# ---------------------------------------------------------------------------
# REQ-04 à REQ-06 : codes défauts et voyant moteur
# ---------------------------------------------------------------------------

@requirement("REQ-04")
def test_req04_surchauffe_a_115_degres(diag):
    """À 115 °C : DTC P0217 stocké et MIL allumé."""
    ecu, tester = diag
    ecu.set_coolant_temp(115)
    assert tester.read_dtcs() == ["P0217"]
    assert ecu.mil_on is True


@requirement("REQ-04")
def test_req04_pas_de_surchauffe_a_110_degres(diag):
    """Valeur limite : à 110 °C, ni DTC ni MIL."""
    ecu, tester = diag
    ecu.set_coolant_temp(110)
    assert tester.read_dtcs() == []
    assert ecu.mil_on is False


@requirement("REQ-05")
def test_req05_service_03_renvoie_43_01_02_17(diag):
    """Réponse 43 01 02 17 quand seul P0217 est présent."""
    ecu, tester = diag
    ecu.set_coolant_temp(115)
    response = tester.request(obd.SERVICE_READ_DTC)
    assert response is not None
    assert obd.unpad(response) == bytes.fromhex("43 01 02 17")


@requirement("REQ-06")
def test_req06_service_04_efface_dtc_et_mil(diag):
    """Réponse 44, puis le service 03 ne renvoie aucun DTC, et le MIL est éteint."""
    ecu, tester = diag
    ecu.set_coolant_temp(115)
    ecu.set_coolant_temp(90)                  # le défaut est réparé
    response = tester.request(obd.SERVICE_CLEAR_DTC)
    assert response is not None
    assert obd.unpad(response) == bytes.fromhex("44")
    assert tester.read_dtcs() == []
    assert ecu.mil_on is False


# ---------------------------------------------------------------------------
# REQ-07 : PID non supporté
# ---------------------------------------------------------------------------

@requirement("REQ-07")
@pytest.mark.parametrize("pid", [0x00, 0x42, 0xA6])
def test_req07_pid_non_supporte_aucune_reponse(diag, pid):
    """Aucune réponse dans un délai de 200 ms."""
    ecu, tester = diag
    assert tester.timeout >= 0.2              # l'outil attend bien au moins 200 ms
    assert tester.request(obd.SERVICE_CURRENT_DATA, pid) is None
