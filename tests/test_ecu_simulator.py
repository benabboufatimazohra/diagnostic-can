"""
test_ecu_simulator.py : tests de l'ECU moteur simulé.

Deux niveaux de tests :
  A. la logique seule (handle_request), sans bus CAN : rapide et précis ;
  B. l'ECU branché sur un vrai bus CAN virtuel python-can : on vérifie qu'il
     répond sur le bon identifiant, dans le bon délai, et qu'il ignore le reste.

Lancer :  python -m pytest -v tests/test_ecu_simulator.py
"""

import time
import uuid

import can
import pytest

import obd_protocol as obd
from ecu_simulator import EngineEcu


def frame(hex_string: str) -> bytes:
    return bytes.fromhex(hex_string)


# ---------------------------------------------------------------------------
# Fixtures : ce que pytest prépare avant chaque test (et range après)
# ---------------------------------------------------------------------------

@pytest.fixture
def ecu():
    """Un ECU sans bus (bus=None) : suffisant pour tester handle_request()."""
    return EngineEcu(bus=None, speed_kmh=50, rpm=3000, coolant_temp_c=90)


@pytest.fixture
def bench():
    """Un mini banc de test : un ECU et un testeur sur le même bus virtuel.

    Chaque test reçoit un canal au nom unique, pour que les tests ne se
    mélangent pas. Le code après « yield » s'exécute à la fin du test,
    même si le test a échoué : on arrête l'ECU et on ferme les bus.
    """
    channel = f"test-{uuid.uuid4()}"
    ecu_bus = can.Bus(interface="virtual", channel=channel)
    tester_bus = can.Bus(interface="virtual", channel=channel)
    engine = EngineEcu(ecu_bus, speed_kmh=50, rpm=3000, coolant_temp_c=90)
    engine.start()
    yield engine, tester_bus
    engine.stop()
    ecu_bus.shutdown()
    tester_bus.shutdown()


def send(tester_bus, data, arbitration_id=obd.FUNCTIONAL_REQUEST_ID):
    tester_bus.send(can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=False))


# ---------------------------------------------------------------------------
# A. Logique de diagnostic, sans bus
# ---------------------------------------------------------------------------

def test_vitesse(ecu):                                                  # REQ-01
    assert ecu.handle_request(obd.build_request(0x01, 0x0D)) == frame("03 41 0D 32 55 55 55 55")


def test_regime(ecu):                                                   # REQ-02
    assert ecu.handle_request(obd.build_request(0x01, 0x0C)) == frame("04 41 0C 2E E0 55 55 55")


def test_temperature(ecu):                                              # REQ-03
    assert ecu.handle_request(obd.build_request(0x01, 0x05)) == frame("03 41 05 82 55 55 55 55")


def test_la_reponse_suit_l_etat_du_moteur(ecu):
    ecu.set_speed(120)
    response = ecu.handle_request(obd.build_request(0x01, 0x0D))
    assert obd.parse_pid_response(response) == (0x0D, 120)


def test_pas_de_dtc_au_demarrage(ecu):
    assert ecu.dtcs == []
    assert ecu.mil_on is False
    assert ecu.handle_request(obd.build_request(0x03)) == frame("02 43 00 55 55 55 55 55")


def test_surchauffe_stocke_p0217_et_allume_le_mil(ecu):                # REQ-04
    ecu.set_coolant_temp(115)
    assert ecu.dtcs == ["P0217"]
    assert ecu.mil_on is True


def test_110_degres_n_est_pas_une_surchauffe(ecu):                     # limite de REQ-04
    ecu.set_coolant_temp(110)
    assert ecu.dtcs == []
    assert ecu.mil_on is False


def test_le_dtc_n_est_stocke_qu_une_fois(ecu):
    ecu.set_coolant_temp(115)
    ecu.set_coolant_temp(120)
    assert ecu.dtcs == ["P0217"]


def test_ecu_demarre_deja_en_surchauffe():
    engine = EngineEcu(bus=None, coolant_temp_c=130)
    assert engine.dtcs == ["P0217"] and engine.mil_on


def test_service_03_renvoie_le_dtc(ecu):                               # REQ-05
    ecu.set_coolant_temp(115)
    assert ecu.handle_request(obd.build_request(0x03)) == frame("04 43 01 02 17 55 55 55")


def test_service_04_efface_les_dtc_et_eteint_le_mil(ecu):              # REQ-06
    ecu.set_coolant_temp(115)
    ecu.set_coolant_temp(90)
    assert ecu.handle_request(obd.build_request(0x04)) == frame("01 44 55 55 55 55 55 55")
    assert ecu.dtcs == [] and ecu.mil_on is False
    assert obd.parse_dtc_response(ecu.handle_request(obd.build_request(0x03))) == []


def test_le_defaut_revient_si_la_surchauffe_continue(ecu):
    ecu.set_coolant_temp(115)
    ecu.handle_request(obd.build_request(0x04))
    ecu.set_coolant_temp(116)          # nouvelle mesure, toujours trop chaude
    assert ecu.dtcs == ["P0217"] and ecu.mil_on


@pytest.mark.parametrize("request_frame", [
    obd.build_request(0x01, 0x42),     # PID non supporté (REQ-07)
    obd.build_request(0x01, 0x00),     # PID 0x00 non géré par notre ECU
    obd.build_request(0x01),           # service 01 sans PID
    obd.build_request(0x09, 0x02),     # service 09 (numéro VIN) non supporté
    frame("00 00 00 00 00 00 00 00"),  # trame invalide
])
def test_requetes_ignorees(ecu, request_frame):                        # REQ-07
    assert ecu.handle_request(request_frame) is None


# ---------------------------------------------------------------------------
# B. ECU branché sur un bus CAN virtuel
# ---------------------------------------------------------------------------

def test_reponse_sur_0x7E8_en_moins_de_100_ms(bench):                  # REQ-01
    engine, tester = bench
    start = time.perf_counter()
    send(tester, obd.build_request(0x01, 0x0D))
    reply = tester.recv(timeout=1.0)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert reply is not None, "l'ECU n'a pas répondu"
    assert reply.arbitration_id == obd.ECU_RESPONSE_ID
    assert reply.is_extended_id is False
    assert bytes(reply.data) == frame("03 41 0D 32 55 55 55 55")
    assert elapsed_ms < 100


def test_pid_non_supporte_aucune_reponse_en_200_ms(bench):             # REQ-07
    engine, tester = bench
    send(tester, obd.build_request(0x01, 0x42))
    assert tester.recv(timeout=0.2) is None


def test_trame_d_un_autre_calculateur_ignoree(bench):
    engine, tester = bench
    send(tester, obd.build_request(0x01, 0x0D), arbitration_id=0x123)
    assert tester.recv(timeout=0.2) is None


def test_scenario_complet_surchauffe_lecture_effacement(bench):        # REQ-04, 05, 06
    engine, tester = bench
    engine.set_coolant_temp(115)

    send(tester, obd.build_request(0x03))
    assert obd.parse_dtc_response(bytes(tester.recv(timeout=1.0).data)) == ["P0217"]

    engine.set_coolant_temp(90)
    send(tester, obd.build_request(0x04))
    assert bytes(tester.recv(timeout=1.0).data) == frame("01 44 55 55 55 55 55 55")

    send(tester, obd.build_request(0x03))
    assert obd.parse_dtc_response(bytes(tester.recv(timeout=1.0).data)) == []
    assert engine.mil_on is False
