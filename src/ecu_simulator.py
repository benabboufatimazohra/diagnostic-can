"""
ecu_simulator.py : le calculateur moteur (ECU) simulé.

L'ECU joue le rôle du calculateur d'une voiture :
  - il garde en mémoire l'état du moteur (vitesse, régime, température) ;
  - il écoute le bus CAN et répond aux requêtes OBD-II (ID 0x7DF -> 0x7E8) ;
  - il surveille la température : au-dessus de 110 °C, il stocke le code
    défaut P0217 et allume le voyant moteur MIL (REQ-04).

Toutes les règles du protocole viennent de obd_protocol.py.
Ce fichier contient seulement le « comportement » du calculateur.

Démonstration :  python src/ecu_simulator.py
"""

import logging
import threading

import can

import obd_protocol as obd

log = logging.getLogger("ECU")


class EngineEcu:
    """Calculateur moteur simulé, branché sur un bus CAN python-can.

    Le can.Notifier de python-can (voir start()) lit le bus dans un thread
    et appelle automatiquement on_message_received() à chaque trame reçue.
    """

    def __init__(self, bus: can.BusABC, speed_kmh: float = 0, rpm: float = 800,
                 coolant_temp_c: float = 90):
        self.bus = bus
        self.speed_kmh = speed_kmh
        self.rpm = rpm
        self.coolant_temp_c = coolant_temp_c
        self.dtcs: list[str] = []   # codes défauts stockés
        self.mil_on = False         # voyant moteur (Malfunction Indicator Lamp)
        self._notifier: can.Notifier | None = None
        self._lock = threading.Lock()  # le Notifier tourne dans un autre thread
        self._check_overheat()

    # ------------------------------------------------------------------
    # 1. État du moteur (ce que mesureraient les capteurs)
    # ------------------------------------------------------------------

    def set_speed(self, speed_kmh: float) -> None:
        with self._lock:
            self.speed_kmh = speed_kmh

    def set_rpm(self, rpm: float) -> None:
        with self._lock:
            self.rpm = rpm

    def set_coolant_temp(self, temp_c: float) -> None:
        """Nouvelle mesure de température : on vérifie aussitôt la surchauffe."""
        with self._lock:
            self.coolant_temp_c = temp_c
            self._check_overheat()

    def _check_overheat(self) -> None:
        """REQ-04 : au-dessus de 110 °C, stocker P0217 et allumer le MIL."""
        if self.coolant_temp_c > obd.OVERHEAT_THRESHOLD_C:
            if obd.DTC_OVERHEAT not in self.dtcs:
                self.dtcs.append(obd.DTC_OVERHEAT)
                log.warning("Surchauffe (%s °C) : DTC %s stocké, MIL allumé",
                            self.coolant_temp_c, obd.DTC_OVERHEAT)
            self.mil_on = True

    # ------------------------------------------------------------------
    # 2. Logique de diagnostic (sans bus : facile à tester)
    # ------------------------------------------------------------------

    def handle_request(self, data: bytes) -> bytes | None:
        """Reçoit les 8 octets d'une requête et renvoie la réponse, ou None.

        None veut dire « ne rien répondre » : c'est le cas pour un PID ou un
        service non supporté (REQ-07, SAE J1979) et pour une trame invalide.
        """
        try:
            service, pid = obd.parse_request(data)
        except obd.ObdError:
            return None

        with self._lock:
            if service == obd.SERVICE_CURRENT_DATA:            # REQ-01, 02, 03
                values = {
                    obd.PID_VEHICLE_SPEED: self.speed_kmh,
                    obd.PID_ENGINE_RPM: self.rpm,
                    obd.PID_COOLANT_TEMP: self.coolant_temp_c,
                }
                if pid not in values:
                    return None                                # REQ-07
                return obd.build_pid_response(pid, values[pid])

            if service == obd.SERVICE_READ_DTC:                # REQ-05
                return obd.build_dtc_response(self.dtcs)

            if service == obd.SERVICE_CLEAR_DTC:               # REQ-06
                self.dtcs.clear()
                self.mil_on = False
                log.info("DTC effacés, MIL éteint")
                return obd.build_clear_dtc_response()

        return None  # service non supporté

    # ------------------------------------------------------------------
    # 3. Branchement sur le bus CAN
    # ------------------------------------------------------------------

    def on_message_received(self, msg: can.Message) -> None:
        """Appelée par python-can à chaque trame qui passe sur le bus."""
        if msg.arbitration_id != obd.FUNCTIONAL_REQUEST_ID or msg.is_extended_id:
            return  # cette trame ne s'adresse pas à nous
        log.info("Requête  %03X : %s", msg.arbitration_id, obd.to_hex(msg.data))
        response = self.handle_request(bytes(msg.data))
        if response is None:
            log.info("Pas de réponse (requête non supportée)")
            return
        self.bus.send(can.Message(arbitration_id=obd.ECU_RESPONSE_ID,
                                  data=response, is_extended_id=False))
        log.info("Réponse  %03X : %s", obd.ECU_RESPONSE_ID, obd.to_hex(response))

    def start(self) -> None:
        """Démarre l'écoute du bus en arrière-plan (dans un thread)."""
        # timeout=0.1 : le thread vérifie toutes les 100 ms s'il doit s'arrêter
        self._notifier = can.Notifier(self.bus, [self.on_message_received], timeout=0.1)

    def stop(self) -> None:
        """Arrête l'écoute du bus."""
        if self._notifier is not None:
            self._notifier.stop()
            self._notifier = None


# ----------------------------------------------------------------------
# Démonstration : un ECU et un « testeur » sur le même bus virtuel
# ----------------------------------------------------------------------

def demo() -> None:
    logging.basicConfig(level=logging.INFO, format="%(name)-7s %(message)s")
    channel = "obd-demo"
    ecu_bus = can.Bus(interface="virtual", channel=channel)
    tester_bus = can.Bus(interface="virtual", channel=channel)
    ecu = EngineEcu(ecu_bus, speed_kmh=50, rpm=3000, coolant_temp_c=90)
    ecu.start()

    def ask(service, pid=None, label=""):
        print(f"\n>>> {label}")
        tester_bus.send(can.Message(arbitration_id=obd.FUNCTIONAL_REQUEST_ID,
                                    data=obd.build_request(service, pid), is_extended_id=False))
        reply = tester_bus.recv(timeout=0.2)
        return None if reply is None else bytes(reply.data)

    try:
        for pid, name in [(obd.PID_VEHICLE_SPEED, "vitesse"), (obd.PID_ENGINE_RPM, "régime"),
                          (obd.PID_COOLANT_TEMP, "température")]:
            reply = ask(obd.SERVICE_CURRENT_DATA, pid, f"Lecture {name}")
            print("    valeur décodée :", obd.parse_pid_response(reply)[1])

        print("\n>>> Le moteur chauffe : 115 °C")
        ecu.set_coolant_temp(115)
        reply = ask(obd.SERVICE_READ_DTC, label="Lecture des codes défauts (service 03)")
        print("    DTC :", obd.parse_dtc_response(reply), "| MIL allumé :", ecu.mil_on)

        ecu.set_coolant_temp(90)
        ask(obd.SERVICE_CLEAR_DTC, label="Effacement des codes défauts (service 04)")
        print("    MIL allumé :", ecu.mil_on)

        reply = ask(obd.SERVICE_CURRENT_DATA, 0x42, "PID non supporté 0x42")
        print("    réponse :", reply)
    finally:
        ecu.stop()
        ecu_bus.shutdown()
        tester_bus.shutdown()


if __name__ == "__main__":
    demo()
