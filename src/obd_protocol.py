"""
obd_protocol.py : le protocole OBD-II sur bus CAN (ISO 15765-4 / SAE J1979).

Ce module ne parle à aucun bus. Il sait seulement fabriquer et lire les
8 octets de données d'une trame CAN de diagnostic. Ainsi, le même code sert :
  - à l'ECU simulé (ecu_simulator.py), qui lit des requêtes et écrit des réponses ;
  - à l'outil de diagnostic (diag_tester.py), qui écrit des requêtes et lit des réponses ;
  - aux tests automatisés, qui peuvent tout vérifier sans matériel.

Format d'une trame de diagnostic (ISO-TP, trame unique « Single Frame ») :

    octet 0     octet 1     octets 2 et +       reste
    [longueur]  [service]   [PID / données]     [padding 0x55]

Exemple : requête « vitesse ? » = 02 01 0D 55 55 55 55 55
          réponse « 50 km/h »   = 03 41 0D 32 55 55 55 55
"""

# ---------------------------------------------------------------------------
# 1. Constantes du protocole
# ---------------------------------------------------------------------------

# Identifiants CAN (ISO 15765-4, identifiants 11 bits)
FUNCTIONAL_REQUEST_ID = 0x7DF  # requête « à tous les calculateurs »
ECU_RESPONSE_ID = 0x7E8        # réponse du calculateur moteur (ECU n°1)

FRAME_LENGTH = 8      # une trame CAN classique transporte 8 octets de données
PADDING_BYTE = 0x55   # octet de remplissage des cases inutilisées
MAX_PAYLOAD = 7       # une trame unique ISO-TP : 1 octet de longueur + 7 utiles

# Services OBD-II (SAE J1979)
SERVICE_CURRENT_DATA = 0x01   # lire une donnée temps réel (vitesse, régime…)
SERVICE_READ_DTC = 0x03       # lire les codes défauts stockés
SERVICE_CLEAR_DTC = 0x04      # effacer les codes défauts et éteindre le MIL
POSITIVE_RESPONSE_OFFSET = 0x40  # réponse positive = service + 0x40

# PIDs du service 01 que notre ECU supporte
PID_COOLANT_TEMP = 0x05   # température du liquide de refroidissement (°C)
PID_ENGINE_RPM = 0x0C     # régime moteur (tr/min)
PID_VEHICLE_SPEED = 0x0D  # vitesse du véhicule (km/h)

# Nombre d'octets de données renvoyés pour chaque PID
PID_DATA_LENGTH = {
    PID_COOLANT_TEMP: 1,
    PID_ENGINE_RPM: 2,
    PID_VEHICLE_SPEED: 1,
}
SUPPORTED_PIDS = frozenset(PID_DATA_LENGTH)

# Codes défauts (DTC) utilisés par le projet
DTC_OVERHEAT = "P0217"         # surchauffe moteur
OVERHEAT_THRESHOLD_C = 110     # au-dessus : DTC P0217 + voyant MIL (REQ-04)


class ObdError(ValueError):
    """Erreur levée quand une trame ou une valeur ne respecte pas le protocole."""


# ---------------------------------------------------------------------------
# 2. Outils de base : mise en trame
# ---------------------------------------------------------------------------

def pad(payload: bytes) -> bytes:
    """Ajoute l'octet de longueur ISO-TP devant les données, puis complète à 8 octets.

    pad(b"\\x01\\x0D") -> 02 01 0D 55 55 55 55 55
    """
    if not 1 <= len(payload) <= MAX_PAYLOAD:
        raise ObdError(f"données de {len(payload)} octets : il en faut entre 1 et {MAX_PAYLOAD}")
    frame = bytes([len(payload)]) + bytes(payload)
    return frame + bytes([PADDING_BYTE]) * (FRAME_LENGTH - len(frame))


def unpad(data: bytes) -> bytes:
    """Fait l'inverse de pad() : lit l'octet de longueur et renvoie les données utiles."""
    if len(data) < 2:
        raise ObdError("trame trop courte")
    length = data[0]
    if not 1 <= length <= MAX_PAYLOAD or length > len(data) - 1:
        raise ObdError(f"octet de longueur invalide : {length:#04x}")
    return bytes(data[1:1 + length])


# ---------------------------------------------------------------------------
# 3. Requêtes (outil de diagnostic -> ECU)
# ---------------------------------------------------------------------------

def build_request(service: int, pid: int | None = None) -> bytes:
    """Construit une requête OBD-II de 8 octets.

    build_request(0x01, 0x0D) -> 02 01 0D 55 55 55 55 55  (vitesse ?)
    build_request(0x03)       -> 01 03 55 55 55 55 55 55  (codes défauts ?)
    """
    payload = bytes([service]) if pid is None else bytes([service, pid])
    return pad(payload)


def parse_request(data: bytes) -> tuple[int, int | None]:
    """Lit une requête reçue par l'ECU et renvoie (service, pid).

    pid vaut None pour les services sans PID (03 et 04).
    """
    payload = unpad(data)
    service = payload[0]
    pid = payload[1] if len(payload) >= 2 else None
    return service, pid


# ---------------------------------------------------------------------------
# 4. Valeurs physiques <-> octets (formules SAE J1979)
# ---------------------------------------------------------------------------

def encode_pid_value(pid: int, value: float) -> bytes:
    """Convertit une valeur physique en octets A (et B), côté ECU.

    vitesse     : A = km/h                      (0 à 255)
    régime      : A*256 + B = tr/min * 4        (0 à 16383,75)
    température : A = °C + 40                   (-40 à 215)
    """
    if pid == PID_VEHICLE_SPEED:
        raw = round(value)
        _check_range(raw, 0, 255, "vitesse", value)
        return bytes([raw])
    if pid == PID_ENGINE_RPM:
        raw = round(value * 4)
        _check_range(raw, 0, 0xFFFF, "régime", value)
        return bytes([raw >> 8, raw & 0xFF])  # A = octet de poids fort, B = poids faible
    if pid == PID_COOLANT_TEMP:
        raw = round(value) + 40
        _check_range(raw, 0, 255, "température", value)
        return bytes([raw])
    raise ObdError(f"PID non supporté : {pid:#04x}")


def decode_pid_value(pid: int, data: bytes) -> float:
    """Fait l'inverse de encode_pid_value(), côté outil de diagnostic."""
    expected = PID_DATA_LENGTH.get(pid)
    if expected is None:
        raise ObdError(f"PID non supporté : {pid:#04x}")
    if len(data) != expected:
        raise ObdError(f"PID {pid:#04x} : {expected} octet(s) attendu(s), {len(data)} reçu(s)")
    if pid == PID_VEHICLE_SPEED:
        return data[0]
    if pid == PID_ENGINE_RPM:
        return (data[0] * 256 + data[1]) / 4
    return data[0] - 40  # PID_COOLANT_TEMP


def _check_range(raw: int, low: int, high: int, name: str, value: float) -> None:
    if not low <= raw <= high:
        raise ObdError(f"{name} hors plage : {value}")


# ---------------------------------------------------------------------------
# 5. Codes défauts (DTC) : "P0217" <-> 02 17
# ---------------------------------------------------------------------------
#
#   Octet A = [lettre : 2 bits][chiffre 1 : 2 bits][chiffre 2 : 4 bits]
#   Octet B = [chiffre 3 : 4 bits][chiffre 4 : 4 bits]
#   lettre : 00 = P (moteur), 01 = C (châssis), 10 = B (carrosserie), 11 = U (réseau)
#
#   Exemple P0217 : A = 00 00 0010 = 0x02, B = 0001 0111 = 0x17

DTC_LETTERS = "PCBU"


def encode_dtc(code: str) -> bytes:
    """Convertit un code défaut texte en 2 octets : encode_dtc("P0217") -> 02 17."""
    code = code.strip().upper()
    if (len(code) != 5 or code[0] not in DTC_LETTERS or code[1] not in "0123"
            or any(c not in "0123456789ABCDEF" for c in code[2:])):
        raise ObdError(f"code défaut invalide : {code!r}")
    letter = DTC_LETTERS.index(code[0])
    value = (letter << 14) | (int(code[1]) << 12) | int(code[2:], 16)
    return bytes([value >> 8, value & 0xFF])


def decode_dtc(data: bytes) -> str:
    """Convertit 2 octets en code défaut texte : decode_dtc(02 17) -> "P0217"."""
    if len(data) != 2:
        raise ObdError("un code défaut tient sur exactement 2 octets")
    value = (data[0] << 8) | data[1]
    letter = DTC_LETTERS[value >> 14]
    digit1 = (value >> 12) & 0x3
    rest = value & 0xFFF
    return f"{letter}{digit1}{rest:03X}"


# ---------------------------------------------------------------------------
# 6. Réponses (ECU -> outil de diagnostic)
# ---------------------------------------------------------------------------

def build_pid_response(pid: int, value: float) -> bytes:
    """Réponse au service 01 : build_pid_response(0x0D, 50) -> 03 41 0D 32 55 55 55 55."""
    data = encode_pid_value(pid, value)
    return pad(bytes([SERVICE_CURRENT_DATA + POSITIVE_RESPONSE_OFFSET, pid]) + data)


def build_dtc_response(dtcs: list[str]) -> bytes:
    """Réponse au service 03 : 43, nombre de DTC, puis 2 octets par DTC.

    build_dtc_response(["P0217"]) -> 04 43 01 02 17 55 55 55

    Une trame unique contient au plus 2 DTC (1 + 1 + 2×2 = 6 octets).
    Au-delà, il faudrait une réponse sur plusieurs trames (ISO-TP multi-trame),
    hors du périmètre du projet.
    """
    if len(dtcs) > 2:
        raise ObdError("plus de 2 DTC : réponse multi-trame non gérée")
    payload = bytes([SERVICE_READ_DTC + POSITIVE_RESPONSE_OFFSET, len(dtcs)])
    for code in dtcs:
        payload += encode_dtc(code)
    return pad(payload)


def build_clear_dtc_response() -> bytes:
    """Réponse au service 04 : 01 44 55 55 55 55 55 55."""
    return pad(bytes([SERVICE_CLEAR_DTC + POSITIVE_RESPONSE_OFFSET]))


def parse_response(data: bytes) -> tuple[int, bytes]:
    """Lit une réponse positive et renvoie (service demandé, données qui suivent).

    parse_response(03 41 0D 32 …) -> (0x01, b"\\x0D\\x32")
    """
    payload = unpad(data)
    response_sid = payload[0]
    if response_sid < POSITIVE_RESPONSE_OFFSET:
        raise ObdError(f"pas une réponse positive : {response_sid:#04x}")
    return response_sid - POSITIVE_RESPONSE_OFFSET, payload[1:]


def parse_pid_response(data: bytes) -> tuple[int, float]:
    """Lit une réponse au service 01 et renvoie (pid, valeur physique)."""
    service, rest = parse_response(data)
    if service != SERVICE_CURRENT_DATA or len(rest) < 1:
        raise ObdError("pas une réponse au service 01")
    pid = rest[0]
    return pid, decode_pid_value(pid, rest[1:])


def parse_dtc_response(data: bytes) -> list[str]:
    """Lit une réponse au service 03 et renvoie la liste des codes défauts."""
    service, rest = parse_response(data)
    if service != SERVICE_READ_DTC or len(rest) < 1:
        raise ObdError("pas une réponse au service 03")
    count = rest[0]
    if len(rest) != 1 + 2 * count:
        raise ObdError(f"{count} DTC annoncés, mais {len(rest) - 1} octets reçus")
    return [decode_dtc(rest[1 + 2 * i:3 + 2 * i]) for i in range(count)]


def to_hex(data: bytes) -> str:
    """Affiche une trame de façon lisible : to_hex(b"\\x02\\x01\\x0D") -> "02 01 0D"."""
    return " ".join(f"{b:02X}" for b in data)
