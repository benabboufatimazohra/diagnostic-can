"""
diag_tester.py : l'outil de diagnostic, la « valise » du garagiste.

L'outil envoie des requêtes OBD-II sur le bus CAN (ID 0x7DF), attend la
bonne réponse de l'ECU (ID 0x7E8) et la décode en valeurs lisibles :
vitesse, régime, température, codes défauts.

Il sert à deux choses :
  - à la main : un petit menu dans le terminal ;
  - en automatique : le banc de tests (tests/) l'utilise pour vérifier
    chaque exigence REQ-01 à REQ-07.

Lancer :
  python src/diag_tester.py            menu interactif, avec un ECU simulé
  python src/diag_tester.py --demo     scénario automatique
  python src/diag_tester.py --interface slcan --channel COM5
                                       (phase 2 : vrai bus CAN, sans ECU simulé)
"""

import argparse
import logging
import time

import can

import obd_protocol as obd

log = logging.getLogger("TESTEUR")


class NoResponseError(Exception):
    """L'ECU n'a pas répondu dans le délai imparti."""


class DiagTester:
    """Outil de diagnostic OBD-II branché sur un bus CAN python-can."""

    def __init__(self, bus: can.BusABC, timeout: float = 0.2):
        self.bus = bus
        self.timeout = timeout               # délai d'attente d'une réponse (secondes)
        self.last_response_ms: float | None = None  # temps de réponse de la dernière requête

    # ------------------------------------------------------------------
    # 1. Envoyer une requête et attendre LA bonne réponse
    # ------------------------------------------------------------------

    def request(self, service: int, pid: int | None = None) -> bytes | None:
        """Envoie une requête et renvoie les 8 octets de la réponse, ou None.

        None veut dire : aucune réponse valide pendant self.timeout secondes.
        C'est le comportement attendu pour un PID non supporté (REQ-07).
        """
        self._flush()
        data = obd.build_request(service, pid)
        start = time.perf_counter()
        self.bus.send(can.Message(arbitration_id=obd.FUNCTIONAL_REQUEST_ID,
                                  data=data, is_extended_id=False))
        log.info("Requête  %03X : %s", obd.FUNCTIONAL_REQUEST_ID, obd.to_hex(data))

        deadline = start + self.timeout
        while (remaining := deadline - time.perf_counter()) > 0:
            msg = self.bus.recv(timeout=remaining)
            if msg is None:
                break                         # délai écoulé, rien reçu
            if not self._is_answer(msg, service, pid):
                continue                      # une autre trame : on attend encore
            self.last_response_ms = (time.perf_counter() - start) * 1000
            log.info("Réponse  %03X : %s  (%.1f ms)", msg.arbitration_id,
                     obd.to_hex(msg.data), self.last_response_ms)
            return bytes(msg.data)

        self.last_response_ms = None
        log.info("Pas de réponse en %d ms", self.timeout * 1000)
        return None

    def _flush(self) -> None:
        """Vide les trames déjà reçues, pour ne pas lire une vieille réponse."""
        while self.bus.recv(timeout=0) is not None:
            pass

    @staticmethod
    def _is_answer(msg: can.Message, service: int, pid: int | None) -> bool:
        """Vérifie que la trame reçue répond bien à NOTRE requête."""
        if msg.arbitration_id != obd.ECU_RESPONSE_ID or msg.is_extended_id:
            return False                      # pas envoyée par l'ECU moteur
        try:
            answered_service, rest = obd.parse_response(bytes(msg.data))
        except obd.ObdError:
            return False                      # trame mal formée
        if answered_service != service:
            return False                      # réponse à un autre service
        if service == obd.SERVICE_CURRENT_DATA and (not rest or rest[0] != pid):
            return False                      # réponse à un autre PID
        return True

    # ------------------------------------------------------------------
    # 2. Fonctions pratiques : une par donnée
    # ------------------------------------------------------------------

    def read_pid(self, pid: int) -> float:
        """Lit une donnée temps réel (service 01) et renvoie sa valeur physique."""
        response = self.request(obd.SERVICE_CURRENT_DATA, pid)
        if response is None:
            raise NoResponseError(f"pas de réponse au PID {pid:#04x}")
        return obd.parse_pid_response(response)[1]

    def read_speed(self) -> float:
        return self.read_pid(obd.PID_VEHICLE_SPEED)

    def read_rpm(self) -> float:
        return self.read_pid(obd.PID_ENGINE_RPM)

    def read_coolant_temp(self) -> float:
        return self.read_pid(obd.PID_COOLANT_TEMP)

    def read_dtcs(self) -> list[str]:
        """Lit les codes défauts stockés (service 03)."""
        response = self.request(obd.SERVICE_READ_DTC)
        if response is None:
            raise NoResponseError("pas de réponse au service 03")
        return obd.parse_dtc_response(response)

    def clear_dtcs(self) -> None:
        """Efface les codes défauts et éteint le MIL (service 04)."""
        if self.request(obd.SERVICE_CLEAR_DTC) is None:
            raise NoResponseError("pas de réponse au service 04")


# ----------------------------------------------------------------------
# 3. Programme en ligne de commande : menu et démonstration
# ----------------------------------------------------------------------

MENU = """
=== Outil de diagnostic OBD-II ===
 1. Lire la vitesse            4. Lire les codes défauts (service 03)
 2. Lire le régime moteur      5. Effacer les codes défauts (service 04)
 3. Lire la température        6. [simulation] Faire chauffer le moteur à 115 °C
 q. Quitter                    7. [simulation] Refroidir le moteur à 90 °C"""


def run_menu(tester: DiagTester, ecu=None, ask=input) -> None:
    """Menu interactif. ecu est l'ECU simulé (None sur un vrai bus)."""
    actions = {
        "1": lambda: print(f"Vitesse      : {tester.read_speed():g} km/h"),
        "2": lambda: print(f"Régime       : {tester.read_rpm():g} tr/min"),
        "3": lambda: print(f"Température  : {tester.read_coolant_temp():g} °C"),
        "4": lambda: print(f"Codes défauts: {tester.read_dtcs() or 'aucun'}"),
        "5": lambda: (tester.clear_dtcs(), print("Codes défauts effacés")),
    }
    if ecu is not None:
        actions["6"] = lambda: (ecu.set_coolant_temp(115), print("Moteur à 115 °C"))
        actions["7"] = lambda: (ecu.set_coolant_temp(90), print("Moteur à 90 °C"))

    while True:
        print(MENU)
        choice = ask("Choix : ").strip().lower()
        if choice == "q":
            return
        action = actions.get(choice)
        if action is None:
            print("Choix inconnu")
            continue
        try:
            action()
        except NoResponseError as error:
            print("Erreur :", error)


def run_demo(tester: DiagTester, ecu) -> None:
    """Scénario automatique : lecture des valeurs, surchauffe, lecture et effacement du défaut."""
    print(f"Vitesse : {tester.read_speed():g} km/h | Régime : {tester.read_rpm():g} tr/min"
          f" | Température : {tester.read_coolant_temp():g} °C")
    print("Codes défauts :", tester.read_dtcs())
    print("\n-- Le moteur chauffe à 115 °C --")
    ecu.set_coolant_temp(115)
    print(f"Température : {tester.read_coolant_temp():g} °C | Codes défauts : {tester.read_dtcs()}"
          f" | MIL : {'allumé' if ecu.mil_on else 'éteint'}")
    print("\n-- Le garagiste répare, puis efface le défaut --")
    ecu.set_coolant_temp(90)
    tester.clear_dtcs()
    print(f"Codes défauts : {tester.read_dtcs()} | MIL : {'allumé' if ecu.mil_on else 'éteint'}")
    print("\n-- PID non supporté 0x42 --")
    print("Réponse :", tester.request(obd.SERVICE_CURRENT_DATA, 0x42))


def main(argv: list[str] | None = None, ask=input) -> None:
    parser = argparse.ArgumentParser(description="Outil de diagnostic OBD-II sur bus CAN")
    parser.add_argument("--interface", default="virtual",
                        help="interface python-can : virtual (défaut), slcan, pcan…")
    parser.add_argument("--channel", default="obd-demo", help="canal du bus (ex. COM5)")
    parser.add_argument("--demo", action="store_true", help="scénario automatique")
    parser.add_argument("-v", "--verbose", action="store_true", help="afficher les trames")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(name)-8s %(message)s")

    bus = can.Bus(interface=args.interface, channel=args.channel)
    ecu, ecu_bus = None, None
    if args.interface == "virtual":
        # Pas de vraie voiture : on branche un ECU simulé sur le même bus virtuel
        from ecu_simulator import EngineEcu
        ecu_bus = can.Bus(interface="virtual", channel=args.channel)
        ecu = EngineEcu(ecu_bus, speed_kmh=50, rpm=3000, coolant_temp_c=90)
        ecu.start()

    tester = DiagTester(bus)
    try:
        if args.demo:
            if ecu is None:
                parser.error("--demo fonctionne seulement avec l'interface virtual")
            run_demo(tester, ecu)
        else:
            run_menu(tester, ecu, ask)
    finally:
        if ecu is not None:
            ecu.stop()
            ecu_bus.shutdown()
        bus.shutdown()


if __name__ == "__main__":
    main()
