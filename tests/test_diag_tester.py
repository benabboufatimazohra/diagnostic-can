"""
test_diag_tester.py : tests de l'outil de diagnostic.

Trois groupes :
  A. l'outil face à l'ECU simulé, sur un bus virtuel (fixture « diag ») ;
  B. l'outil face à un faux bus (FakeBus) qui renvoie des trames choisies
     à l'avance : on vérifie que l'outil garde seulement LA bonne réponse ;
  C. le programme en ligne de commande (démo et menu).

Lancer :  python -m pytest -v tests/test_diag_tester.py
"""

import time

import can
import pytest

import obd_protocol as obd
import diag_tester
from diag_tester import DiagTester, NoResponseError


# ---------------------------------------------------------------------------
# A. Face à l'ECU simulé
# ---------------------------------------------------------------------------

def test_lecture_des_trois_valeurs(diag):                     # REQ-01, 02, 03
    ecu, tester = diag
    assert tester.read_speed() == 50
    assert tester.read_rpm() == 3000
    assert tester.read_coolant_temp() == 90


def test_les_valeurs_suivent_le_moteur(diag):
    ecu, tester = diag
    ecu.set_speed(130)
    ecu.set_rpm(4500.5)
    ecu.set_coolant_temp(-10)
    assert tester.read_speed() == 130
    assert tester.read_rpm() == 4500.5
    assert tester.read_coolant_temp() == -10


def test_temps_de_reponse_mesure(diag):                       # REQ-01
    ecu, tester = diag
    tester.read_speed()
    assert tester.last_response_ms is not None
    assert tester.last_response_ms < 100


def test_lecture_et_effacement_des_dtc(diag):                 # REQ-04, 05, 06
    ecu, tester = diag
    assert tester.read_dtcs() == []
    ecu.set_coolant_temp(115)
    assert tester.read_dtcs() == ["P0217"]
    ecu.set_coolant_temp(90)
    tester.clear_dtcs()
    assert tester.read_dtcs() == []
    assert ecu.mil_on is False


def test_pid_non_supporte_silence_pendant_200_ms(diag):       # REQ-07
    ecu, tester = diag
    start = time.perf_counter()
    assert tester.request(obd.SERVICE_CURRENT_DATA, 0x42) is None
    elapsed = time.perf_counter() - start
    assert 0.19 <= elapsed < 0.5        # l'outil a bien attendu tout le délai
    assert tester.last_response_ms is None


def test_read_pid_non_supporte_leve_une_erreur(diag):
    ecu, tester = diag
    with pytest.raises(NoResponseError):
        tester.read_pid(0x42)


def test_sans_ecu_sur_le_bus():
    bus = can.Bus(interface="virtual", channel="bus-vide-sans-ecu")
    try:
        tester = DiagTester(bus, timeout=0.05)
        with pytest.raises(NoResponseError):
            tester.read_speed()
        with pytest.raises(NoResponseError):
            tester.read_dtcs()
        with pytest.raises(NoResponseError):
            tester.clear_dtcs()
    finally:
        bus.shutdown()


# ---------------------------------------------------------------------------
# B. Face à un faux bus : tri des trames reçues
# ---------------------------------------------------------------------------

class FakeBus:
    """Faux bus CAN (un « bouchon », ou stub) pour les tests.

    Quand l'outil envoie une requête, le faux bus « reçoit » les trames
    prévues dans replies, dans l'ordre. Il garde aussi les trames envoyées.
    """

    def __init__(self, replies):
        self.replies = replies
        self.queue = []
        self.sent = []

    def send(self, msg):
        self.sent.append(msg)
        self.queue = list(self.replies)

    def recv(self, timeout=None):
        return self.queue.pop(0) if self.queue else None


def msg(arbitration_id, hex_data, extended=False):
    return can.Message(arbitration_id=arbitration_id, data=bytes.fromhex(hex_data),
                       is_extended_id=extended)


def test_la_requete_est_envoyee_sur_0x7DF():
    bus = FakeBus([msg(0x7E8, "03 41 0D 32 55 55 55 55")])
    DiagTester(bus).read_speed()
    sent = bus.sent[0]
    assert sent.arbitration_id == obd.FUNCTIONAL_REQUEST_ID
    assert sent.is_extended_id is False
    assert bytes(sent.data) == bytes.fromhex("02 01 0D 55 55 55 55 55")


def test_ignore_les_trames_qui_ne_repondent_pas_a_la_requete():
    bus = FakeBus([
        msg(0x123, "03 41 0D 63 55 55 55 55"),                  # mauvais identifiant
        msg(0x7E8, "03 41 0D 63 55 55 55 55", extended=True),   # identifiant 29 bits
        msg(0x7E8, "00 00 00 00 00 00 00 00"),                  # trame invalide
        msg(0x7E8, "04 41 0C 2E E0 55 55 55"),                  # réponse à un autre PID
        msg(0x7E8, "02 43 00 55 55 55 55 55"),                  # réponse à un autre service
        msg(0x7E8, "03 41 0D 32 55 55 55 55"),                  # LA bonne réponse : 50 km/h
    ])
    assert DiagTester(bus).read_speed() == 50


def test_seulement_des_mauvaises_trames_donne_none():
    bus = FakeBus([msg(0x123, "03 41 0D 63 55 55 55 55")])
    assert DiagTester(bus).request(obd.SERVICE_CURRENT_DATA, 0x0D) is None


def test_une_vieille_reponse_est_videe_avant_la_requete():
    bus = FakeBus([msg(0x7E8, "03 41 0D 32 55 55 55 55")])
    bus.queue = [msg(0x7E8, "03 41 0D 63 55 55 55 55")]          # 99 km/h, reçue AVANT la requête
    assert DiagTester(bus).read_speed() == 50


# ---------------------------------------------------------------------------
# C. Le programme en ligne de commande
# ---------------------------------------------------------------------------

def test_demo(capsys):
    diag_tester.main(["--demo", "--channel", "test-demo"])
    output = capsys.readouterr().out
    assert "Vitesse : 50 km/h" in output
    assert "['P0217']" in output
    assert "Réponse : None" in output


def test_menu(capsys):
    choices = iter(["1", "6", "4", "5", "4", "x", "q"])
    diag_tester.main(["--channel", "test-menu"], ask=lambda prompt: next(choices))
    output = capsys.readouterr().out
    assert "Vitesse      : 50 km/h" in output
    assert "Codes défauts: ['P0217']" in output
    assert "Codes défauts effacés" in output
    assert "Codes défauts: aucun" in output
    assert "Choix inconnu" in output
