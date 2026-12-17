"""
test_obd_protocol.py : tests unitaires du module obd_protocol.

Chaque test vérifie une seule chose. On utilise les trames d'exemple du
README et du cahier des charges, pour être sûr que le code fait ce qui est écrit.

Lancer les tests :   python -m pytest -v
"""

import pytest

import obd_protocol as obd
from obd_protocol import ObdError


def frame(hex_string: str) -> bytes:
    """Petit outil : frame("02 01 0D") -> b"\\x02\\x01\\x0D"."""
    return bytes.fromhex(hex_string)


# ---------------------------------------------------------------------------
# Mise en trame (pad / unpad)
# ---------------------------------------------------------------------------

def test_pad_complete_a_8_octets_avec_0x55():
    assert obd.pad(frame("01 0D")) == frame("02 01 0D 55 55 55 55 55")


def test_pad_refuse_plus_de_7_octets():
    with pytest.raises(ObdError):
        obd.pad(bytes(8))


def test_unpad_est_l_inverse_de_pad():
    assert obd.unpad(obd.pad(frame("41 0D 32"))) == frame("41 0D 32")


@pytest.mark.parametrize("bad", ["00 01 0D 55 55 55 55 55",   # longueur 0
                                 "09 01 0D 55 55 55 55 55",   # longueur > 7
                                 "05 01 0D"])                 # trame tronquée
def test_unpad_refuse_un_octet_de_longueur_invalide(bad):
    with pytest.raises(ObdError):
        obd.unpad(frame(bad))


# ---------------------------------------------------------------------------
# Requêtes
# ---------------------------------------------------------------------------

def test_requete_vitesse_identique_au_readme():
    assert obd.build_request(0x01, 0x0D) == frame("02 01 0D 55 55 55 55 55")


def test_requete_sans_pid_service_03():
    assert obd.build_request(0x03) == frame("01 03 55 55 55 55 55 55")


def test_parse_request_avec_pid():
    assert obd.parse_request(frame("02 01 0C 55 55 55 55 55")) == (0x01, 0x0C)


def test_parse_request_sans_pid():
    assert obd.parse_request(frame("01 04 55 55 55 55 55 55")) == (0x04, None)


# ---------------------------------------------------------------------------
# Formules SAE J1979 (REQ-01, REQ-02, REQ-03)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("pid, value, raw", [
    (obd.PID_VEHICLE_SPEED, 50, "32"),        # REQ-01 : 0x32 = 50 km/h
    (obd.PID_VEHICLE_SPEED, 0, "00"),
    (obd.PID_VEHICLE_SPEED, 255, "FF"),
    (obd.PID_ENGINE_RPM, 3000, "2E E0"),      # REQ-02 : 3000*4 = 12000 = 0x2EE0
    (obd.PID_ENGINE_RPM, 850.25, "0D 49"),    # précision de 0,25 tr/min
    (obd.PID_COOLANT_TEMP, 90, "82"),         # REQ-03 : 90 + 40 = 130 = 0x82
    (obd.PID_COOLANT_TEMP, -40, "00"),
    (obd.PID_COOLANT_TEMP, 115, "9B"),        # cas de surchauffe de REQ-04
])
def test_encodage_et_decodage_des_valeurs(pid, value, raw):
    assert obd.encode_pid_value(pid, value) == frame(raw)
    assert obd.decode_pid_value(pid, frame(raw)) == value


@pytest.mark.parametrize("pid, value", [
    (obd.PID_VEHICLE_SPEED, 256),
    (obd.PID_VEHICLE_SPEED, -1),
    (obd.PID_ENGINE_RPM, 20000),
    (obd.PID_COOLANT_TEMP, -41),
    (obd.PID_COOLANT_TEMP, 216),
])
def test_valeur_hors_plage_refusee(pid, value):
    with pytest.raises(ObdError):
        obd.encode_pid_value(pid, value)


def test_pid_non_supporte_refuse():
    with pytest.raises(ObdError):
        obd.encode_pid_value(0x42, 10)
    with pytest.raises(ObdError):
        obd.decode_pid_value(0x42, frame("10"))


def test_decodage_refuse_le_mauvais_nombre_d_octets():
    with pytest.raises(ObdError):
        obd.decode_pid_value(obd.PID_ENGINE_RPM, frame("2E"))


# ---------------------------------------------------------------------------
# Codes défauts (DTC)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("code, raw", [
    ("P0217", "02 17"),   # surchauffe moteur (REQ-04, REQ-05)
    ("P0300", "03 00"),
    ("C0035", "40 35"),
    ("B1234", "92 34"),
    ("U0100", "C1 00"),
    ("P2A0F", "2A 0F"),
])
def test_dtc_aller_retour(code, raw):
    assert obd.encode_dtc(code) == frame(raw)
    assert obd.decode_dtc(frame(raw)) == code


@pytest.mark.parametrize("bad", ["X0217", "P4217", "P021", "P02G7", ""])
def test_dtc_invalide_refuse(bad):
    with pytest.raises(ObdError):
        obd.encode_dtc(bad)


# ---------------------------------------------------------------------------
# Réponses de l'ECU
# ---------------------------------------------------------------------------

def test_reponse_vitesse_identique_au_readme():
    assert obd.build_pid_response(0x0D, 50) == frame("03 41 0D 32 55 55 55 55")


def test_lecture_reponse_regime():
    response = obd.build_pid_response(obd.PID_ENGINE_RPM, 3000)
    assert response == frame("04 41 0C 2E E0 55 55 55")
    assert obd.parse_pid_response(response) == (obd.PID_ENGINE_RPM, 3000)


def test_reponse_service_03_contient_43_01_02_17():   # REQ-05
    response = obd.build_dtc_response(["P0217"])
    assert response == frame("04 43 01 02 17 55 55 55")
    assert obd.parse_dtc_response(response) == ["P0217"]


def test_reponse_service_03_sans_dtc():
    response = obd.build_dtc_response([])
    assert response == frame("02 43 00 55 55 55 55 55")
    assert obd.parse_dtc_response(response) == []


def test_reponse_service_03_refuse_plus_de_2_dtc():
    with pytest.raises(ObdError):
        obd.build_dtc_response(["P0217", "P0300", "P0301"])


def test_reponse_service_04():   # REQ-06
    response = obd.build_clear_dtc_response()
    assert response == frame("01 44 55 55 55 55 55 55")
    assert obd.parse_response(response) == (obd.SERVICE_CLEAR_DTC, b"")


def test_parse_response_refuse_une_requete():
    with pytest.raises(ObdError):
        obd.parse_response(frame("02 01 0D 55 55 55 55 55"))


def test_parse_dtc_response_detecte_un_nombre_incoherent():
    with pytest.raises(ObdError):
        obd.parse_dtc_response(frame("04 43 02 02 17 55 55 55"))


def test_to_hex():
    assert obd.to_hex(frame("02 01 0D")) == "02 01 0D"
