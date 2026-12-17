"""
conftest.py : fixtures partagées par tous les fichiers de tests.

pytest lit ce fichier automatiquement : les fixtures définies ici sont
disponibles dans tous les tests, sans import.
"""

import uuid

import can
import pytest

from diag_tester import DiagTester
from ecu_simulator import EngineEcu
from requirement_report import RequirementReport
from requirements_catalog import REQUIREMENTS


# ---------------------------------------------------------------------------
# Option --rapport et marqueur @pytest.mark.requirement("REQ-xx")
# ---------------------------------------------------------------------------

def pytest_addoption(parser):
    parser.addoption("--rapport", action="store_true", default=False,
                     help="génère le rapport de validation et la matrice de traçabilité")


def pytest_configure(config):
    if config.getoption("--rapport"):
        config.pluginmanager.register(RequirementReport(config.rootpath), "requirement-report")


def pytest_collection_modifyitems(items):
    """Refuse un identifiant d'exigence qui n'existe pas (faute de frappe, exigence supprimée…)."""
    for item in items:
        for mark in item.iter_markers("requirement"):
            if len(mark.args) != 1 or mark.args[0] not in REQUIREMENTS:
                raise pytest.UsageError(
                    f"{item.nodeid} : exigence inconnue {mark.args} "
                    f"(exigences connues : {', '.join(REQUIREMENTS)})")


@pytest.fixture
def bench():
    """Un mini banc de test : un ECU et le bus d'un testeur, sur le même bus virtuel.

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


@pytest.fixture
def diag(bench):
    """L'outil de diagnostic branché sur le banc : renvoie (ecu, testeur)."""
    engine, tester_bus = bench
    return engine, DiagTester(tester_bus)
