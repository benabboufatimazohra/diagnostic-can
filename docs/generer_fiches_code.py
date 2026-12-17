"""
Génère les fiches PDF qui expliquent chaque fichier de code (docs/fiches/).

Lancer :  python docs/generer_fiches_code.py
"""
from pathlib import Path

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

# PDF identiques d'une génération à l'autre (pas de date interne) :
# Git ne voit un changement que si le contenu change vraiment.
rl_config.invariant = 1

# ---------------------------------------------------------------- styles
F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Cal", F + "calibri.ttf"))
pdfmetrics.registerFont(TTFont("CalB", F + "calibrib.ttf"))
pdfmetrics.registerFont(TTFont("CalI", F + "calibrii.ttf"))
pdfmetrics.registerFont(TTFont("Mono", F + "consola.ttf"))
registerFontFamily("Cal", normal="Cal", bold="CalB", italic="CalI", boldItalic="CalB")

NAVY = colors.HexColor("#1F3A5F")
TEAL = colors.HexColor("#1B7F86")
LIGHT = colors.HexColor("#EEF3F8")
GRID = colors.HexColor("#C5D1DE")
ORANGE = colors.HexColor("#C8641E")
CODEBG = colors.HexColor("#F4F6F8")

base = ParagraphStyle("b", fontName="Cal", fontSize=9.4, leading=12, textColor=colors.HexColor("#222222"))
small = ParagraphStyle("s", parent=base, fontSize=8.5, leading=10.5)
title = ParagraphStyle("t", parent=base, fontName="CalB", fontSize=17, leading=20, textColor=NAVY)
sub = ParagraphStyle("st", parent=base, fontName="CalI", fontSize=10, leading=13, textColor=TEAL)
h = ParagraphStyle("h", parent=base, fontName="CalB", fontSize=11.5, leading=14, textColor=NAVY,
                   spaceBefore=7, spaceAfter=3)
cell = ParagraphStyle("c", parent=base, fontSize=8.4, leading=10.2)
cellb = ParagraphStyle("cb", parent=cell, fontName="CalB")
head = ParagraphStyle("hd", parent=cell, fontName="CalB", textColor=colors.white)
codestyle = ParagraphStyle("code", fontName="Mono", fontSize=7.9, leading=9.6)

W = 17.6 * cm


def P(t, s=base):
    return Paragraph(t, s)


def m(t):
    """Texte en police code, dans un paragraphe."""
    return f'<font name="Mono" size="8">{t}</font>'


def table(rows, widths, header=True):
    data = []
    for i, r in enumerate(rows):
        st = head if (header and i == 0) else cell
        data.append([c if not isinstance(c, str) else P(c, st) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [("GRID", (0, 0), (-1, -1), 0.4, GRID), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    for i in range(1 if header else 0, len(rows)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(cmds))
    return t


def code(text):
    """Bloc de code sur fond gris."""
    t = Table([[Preformatted(text.strip("\n"), codestyle)]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CODEBG),
                           ("LINEBEFORE", (0, 0), (0, -1), 2.5, TEAL),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def note(text, color=ORANGE, bg="#FBEFE6"):
    t = Table([[P(text, small)]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg)),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, color),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def build(path, doc_title, footer_text, story):
    def footer(c, doc):
        c.saveState()
        c.setFont("Cal", 7.5)
        c.setFillColor(colors.HexColor("#888888"))
        c.drawRightString(A4[0] - 1.7 * cm, 1.0 * cm, f"{footer_text}  ·  page {doc.page}")
        c.restoreState()

    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=1.7 * cm, rightMargin=1.7 * cm,
                            topMargin=1.4 * cm, bottomMargin=1.5 * cm,
                            title=doc_title, author="Projet Diagnostic CAN")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


# ======================================================================
# Fiche 1 : src/obd_protocol.py
# ======================================================================
def fiche_obd_protocol(out):
    s = []
    s += [P("Fiche code : src/obd_protocol.py", title),
          P("Le « dictionnaire » OBD-II du projet : fabriquer et lire les trames de diagnostic", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi sert ce fichier ?", h))
    s.append(P(
        "Ce module contient <b>toutes les règles du protocole OBD-II sur CAN</b> : les identifiants, les services, "
        "les PIDs, les formules de conversion et le format des codes défauts. Il <b>ne parle à aucun bus CAN</b> : "
        "il transforme seulement des valeurs en octets, et des octets en valeurs. Ce choix s'appelle la "
        "<b>séparation des responsabilités</b>. Trois parties du projet réutilisent ce même fichier :"))
    s.append(Spacer(1, 3))
    s.append(table([
        ["Qui l'utilise ?", "Ce qu'il en fait"],
        [m("ecu_simulator.py") + " (à venir)", "Lit les requêtes avec " + m("parse_request()") + ", répond avec "
         + m("build_pid_response()") + ", " + m("build_dtc_response()") + "…"],
        [m("diag_tester.py") + " (à venir)", "Écrit les requêtes avec " + m("build_request()") + ", lit les réponses avec "
         + m("parse_pid_response()") + "…"],
        [m("tests/test_obd_protocol.py"), "Vérifie chaque fonction sans aucun matériel (45 tests)."],
        ["Firmware ESP32 (phase 2)", "Même logique, réécrite en C++ : ce fichier sert de référence."],
    ], [5.6 * cm, 12.0 * cm]))

    s.append(P("2. Anatomie d'une trame de diagnostic", h))
    s.append(P("Une trame CAN classique transporte <b>8 octets</b> de données. En diagnostic (ISO 15765-2, ISO-TP), "
               "le premier octet donne le nombre d'octets utiles. Les cases vides sont remplies avec "
               + m("0x55") + " (le <b>padding</b>)."))
    s.append(Spacer(1, 3))
    s.append(table([
        ["Octet", "0", "1", "2", "3", "4", "5", "6", "7"],
        ["Requête vitesse (ID 0x7DF)", "<b>02</b>", "<b>01</b>", "<b>0D</b>", "55", "55", "55", "55", "55"],
        ["Réponse 50 km/h (ID 0x7E8)", "<b>03</b>", "<b>41</b>", "<b>0D</b>", "<b>32</b>", "55", "55", "55", "55"],
        ["Signification", "longueur", "service", "PID", "valeur A", "padding", "", "", ""],
    ], [4.8 * cm] + [1.6 * cm] * 8))

    s.append(P("3. Organisation du fichier (6 sections)", h))
    s.append(table([
        ["Section", "Contenu", "Éléments clés"],
        ["1. Constantes", "Les « nombres magiques » du protocole, avec un nom lisible.",
         m("FUNCTIONAL_REQUEST_ID = 0x7DF") + ", " + m("PID_VEHICLE_SPEED = 0x0D") + ", " + m("ObdError")],
        ["2. Mise en trame", "Ajouter ou retirer l'octet de longueur et le padding.", m("pad()") + ", " + m("unpad()")],
        ["3. Requêtes", "Côté outil : écrire une requête. Côté ECU : la lire.", m("build_request()") + ", " + m("parse_request()")],
        ["4. Valeurs physiques", "Les formules SAE J1979 (km/h, tr/min, °C) dans les deux sens.",
         m("encode_pid_value()") + ", " + m("decode_pid_value()")],
        ["5. Codes défauts", "Convertir « P0217 » en 2 octets, et l'inverse.", m("encode_dtc()") + ", " + m("decode_dtc()")],
        ["6. Réponses", "Construire et lire les réponses aux services 01, 03 et 04.",
         m("build_pid_response()") + ", " + m("parse_dtc_response()") + ", " + m("to_hex()")],
    ], [3.0 * cm, 6.6 * cm, 8.0 * cm]))

    s.append(P("4. Les formules de conversion (section 4)", h))
    s.append(table([
        ["PID", "Donnée", "Octets", "ECU : valeur → octets", "Outil : octets → valeur", "Exemple"],
        ["0x0D", "Vitesse", "A", "A = km/h", "km/h = A", "50 km/h → " + m("32")],
        ["0x0C", "Régime", "A, B", "A×256+B = tr/min × 4", "tr/min = (A×256+B)/4", "3000 → 12000 → " + m("2E E0")],
        ["0x05", "Température", "A", "A = °C + 40", "°C = A − 40", "90 °C → 130 → " + m("82")],
    ], [1.3 * cm, 2.0 * cm, 1.4 * cm, 4.2 * cm, 4.0 * cm, 4.7 * cm]))
    s.append(Spacer(1, 3))
    s.append(P("Pourquoi « +40 » ? Un octet ne peut pas être négatif (0 à 255). On décale donc de 40 pour coder de −40 °C "
               "à 215 °C. Pourquoi « ×4 » ? Pour garder une précision de 0,25 tr/min avec des nombres entiers. "
               "Une valeur hors plage lève une " + m("ObdError") + " au lieu d'envoyer une trame fausse.", small))

    s.append(P("5. Les codes défauts (section 5)", h))
    s.append(P("Un code comme <b>P0217</b> tient sur 2 octets. On découpe ses 16 bits ainsi :"))
    s.append(Spacer(1, 3))
    s.append(table([
        ["", "Octet A : bits 7-6", "Octet A : bits 5-4", "Octet A : bits 3-0", "Octet B : bits 7-4", "Octet B : bits 3-0"],
        ["Rôle", "lettre (P/C/B/U)", "1er chiffre (0-3)", "2e chiffre", "3e chiffre", "4e chiffre"],
        ["P0217", "00 = P", "00 = 0", "0010 = 2", "0001 = 1", "0111 = 7"],
    ], [1.6 * cm] + [3.2 * cm] * 5))
    s.append(Spacer(1, 3))
    s.append(P("Résultat : A = " + m("0x02") + ", B = " + m("0x17") + ". En Python, on assemble avec les opérateurs de bits : "
               + m("(lettre &lt;&lt; 14) | (chiffre1 &lt;&lt; 12) | int(\"217\", 16)") + ". "
               "Pour décoder, on fait l'inverse avec " + m("&gt;&gt;") + " (décalage) et " + m("&amp;") + " (masque).", small))

    s.append(KeepTogether([P("6. Exemple d'utilisation", h), code('''
>>> import obd_protocol as obd
>>> obd.to_hex(obd.build_request(0x01, obd.PID_VEHICLE_SPEED))    # l'outil demande la vitesse
'02 01 0D 55 55 55 55 55'
>>> obd.parse_request(bytes.fromhex("02010D5555555555"))           # l'ECU lit la requête
(1, 13)
>>> reponse = obd.build_pid_response(obd.PID_VEHICLE_SPEED, 50)    # l'ECU répond 50 km/h
>>> obd.parse_pid_response(reponse)                                # l'outil décode
(13, 50)
>>> obd.to_hex(obd.build_dtc_response(["P0217"]))                  # service 03, REQ-05
'04 43 01 02 17 55 55 55'
''')]))

    s.append(P("7. Notions Python utilisées", h))
    s.append(table([
        ["Notion", "Où ?", "Explication"],
        [m("bytes"), "partout", "Suite d'octets non modifiable. " + m("bytes([2, 1, 13])") + " = 3 octets. "
         + m("data[0]") + " donne un entier entre 0 et 255."],
        [m("bytes.fromhex()"), "exemples, tests", "Crée des octets depuis un texte hexadécimal : "
         + m("bytes.fromhex(\"02 01 0D\")") + "."],
        [m("f\"{b:02X}\""), m("to_hex()"), "Affiche un entier en hexadécimal majuscule sur 2 chiffres : 13 → " + m("0D") + "."],
        [m("&lt;&lt;  &gt;&gt;  &amp;  |"), "DTC, régime", "Décalage gauche/droite, ET (masque), OU (assemblage) sur les bits."],
        [m("int | None"), "signatures", "<b>Annotation de type</b> : le PID est un entier, ou " + m("None") + " s'il n'y en a pas."],
        [m("class ObdError(ValueError)"), "section 1", "Exception <b>personnalisée</b> : on sait tout de suite que l'erreur vient du protocole."],
        [m("tuple[int, bytes]"), "parse_*()", "Une fonction peut renvoyer plusieurs valeurs : " + m("service, data = parse_response(t)") + "."],
    ], [4.2 * cm, 2.6 * cm, 10.8 * cm]))

    s.append(P("8. Choix de conception et limites", h))
    s.append(note(
        "• <b>Fonctions « pures »</b> : pas de bus, pas d'affichage, pas d'état. Elles sont faciles à tester et à réutiliser.<br/>"
        "• <b>Trame unique seulement</b> (« Single Frame », 7 octets utiles maximum) : la réponse au service 03 contient "
        "au plus 2 codes défauts. Pour plus, il faudrait l'ISO-TP multi-trame (ISO 15765-2) : c'est une évolution possible.<br/>"
        "• <b>Padding 0x55</b> : valeur courante en diagnostic. 0x00 ou 0xAA existent aussi selon les constructeurs.<br/>"
        "• <b>Erreurs explicites</b> : une trame invalide lève " + m("ObdError") + " au lieu de renvoyer une valeur fausse en silence.",
        TEAL, "#E8F4F5"))

    build(out, "Fiche code : obd_protocol.py", "Fiche code — src/obd_protocol.py", s)


# ======================================================================
# Fiche 2 : tests/test_obd_protocol.py
# ======================================================================
def fiche_test_obd_protocol(out):
    s = []
    s += [P("Fiche code : tests/test_obd_protocol.py", title),
          P("Les tests unitaires du protocole OBD-II, avec pytest", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi sert ce fichier ?", h))
    s.append(P(
        "Il vérifie <b>automatiquement</b> que chaque fonction de " + m("obd_protocol.py") + " donne le bon résultat. "
        "C'est un <b>test unitaire</b> : on teste une petite unité de code, seule, sans bus CAN ni ECU. "
        "Les 45 tests tournent en moins d'une seconde. On les relance après <b>chaque modification</b> pour vérifier que rien "
        "ne s'est cassé : c'est la <b>non-régression</b>. Plus tard, " + m("tests/test_requirements.py")
        + " testera l'ECU complet, exigence par exigence (REQ-01 à REQ-07)."))

    s.append(P("2. Installer python-can et pytest (une seule fois)", h))
    s.append(P("Dans un terminal PowerShell, ouvert dans le dossier " + m("diagnostic-can") + " :"))
    s.append(Spacer(1, 3))
    s.append(code('''
py -m venv .venv                      # 1. crée un environnement Python isolé dans .venv/
.venv\\Scripts\\Activate.ps1            # 2. l'active : (.venv) apparaît au début de la ligne
pip install -r requirements.txt       # 3. installe python-can et pytest
python -m pytest -v                   # 4. lance les tests
'''))
    s.append(Spacer(1, 3))
    s.append(P("• <b>Pourquoi un environnement virtuel (.venv) ?</b> Les librairies du projet restent dans le projet, sans toucher "
               "au Python de Windows. Le dossier " + m(".venv/") + " est dans " + m(".gitignore") + " : on ne le met pas sur Git, "
               "on partage seulement " + m("requirements.txt") + ".<br/>"
               "• <b>Si l'étape 2 est refusée</b> (« l'exécution de scripts est désactivée »), lance une fois : "
               + m("Set-ExecutionPolicy -Scope CurrentUser RemoteSigned") + ". Ou bien, sans activer : "
               + m(".venv\\Scripts\\python -m pytest -v") + ".<br/>"
               "• <b>Vérifier l'installation :</b> " + m("python -c \"import can, pytest; print(can.__version__, pytest.__version__)\"") + ".",
               small))

    s.append(P("3. Comment pytest fonctionne", h))
    s.append(table([
        ["Mécanisme", "Dans ce fichier", "Explication"],
        ["Découverte automatique", m("test_*.py") + ", " + m("def test_…()"),
         "pytest trouve tout seul les fichiers et les fonctions dont le nom commence par " + m("test_") + "."],
        [m("assert"), m("assert obd.pad(…) == frame(…)"), "Si la condition est fausse, le test échoue et pytest montre les deux valeurs."],
        [m("pytest.raises"), m("with pytest.raises(ObdError):"), "Le test réussit seulement si le code <b>lève bien</b> l'erreur attendue."],
        [m("@pytest.mark.parametrize"), "formules, DTC", "Un seul test, lancé avec plusieurs jeux de données. 8 lignes = 8 tests."],
        [m("pyproject.toml"), m("pythonpath = [\"src\"]"), "Indique à pytest où trouver " + m("obd_protocol.py") + " pour l'" + m("import") + "."],
    ], [3.8 * cm, 5.2 * cm, 8.6 * cm]))

    s.append(P("4. Ce que vérifient les 45 tests", h))
    s.append(table([
        ["Groupe", "Tests", "Ce qui est vérifié", "Lien"],
        ["Mise en trame", "6", "Padding à 8 octets avec 0x55, refus des longueurs invalides, " + m("unpad") + " inverse de " + m("pad") + ".", "ISO 15765-2"],
        ["Requêtes", "4", "La requête vitesse est identique à celle du README ; lecture des requêtes avec et sans PID.", "REQ-01"],
        ["Formules", "15", "Vitesse, régime, température dans les deux sens ; valeurs limites ; refus des valeurs hors plage et des PIDs inconnus.", "REQ-01 à 03"],
        ["Codes défauts", "11", "P0217 ↔ 02 17 et les 4 lettres P, C, B, U ; refus des codes mal formés.", "REQ-04, 05"],
        ["Réponses", "9", "Réponses aux services 01, 03 (avec 0, 1 et 3 DTC) et 04 ; détection des réponses incohérentes.", "REQ-05, 06"],
    ], [2.8 * cm, 1.2 * cm, 11.3 * cm, 2.3 * cm]))

    s.append(KeepTogether([
        P("5. Un test décortiqué", h),
        code('''
@pytest.mark.parametrize("code, raw", [
    ("P0217", "02 17"),   # surchauffe moteur (REQ-04, REQ-05)
    ("U0100", "C1 00"),   # ...
])
def test_dtc_aller_retour(code, raw):
    assert obd.encode_dtc(code) == frame(raw)    # texte  -> octets
    assert obd.decode_dtc(frame(raw)) == code    # octets -> texte
'''),
        Spacer(1, 3),
        P("Ce test vérifie les <b>deux sens</b> (encoder puis décoder) avec chaque ligne du tableau. Les valeurs attendues "
          "sont calculées <b>à la main</b> à partir de la norme, et non recopiées depuis le code : sinon, le test validerait "
          "les erreurs du code. Le petit outil " + m("frame(\"02 17\")") + " rend les tests lisibles comme des trames réelles.", small),
    ]))

    s.append(KeepTogether([P("6. Lire le résultat", h), code('''
tests/test_obd_protocol.py::test_requete_vitesse_identique_au_readme PASSED      [ 24%]
tests/test_obd_protocol.py::test_dtc_aller_retour[P0217-02 17] PASSED            [ 62%]
...
============================== 45 passed in 0.11s ==============================
'''), Spacer(1, 3), P("<b>PASSED</b> = réussi. <b>FAILED</b> = échoué : pytest affiche la ligne, la valeur obtenue et la valeur attendue. "
               "Options utiles : " + m("-v") + " (détail de chaque test), " + m("-k dtc") + " (seulement les tests dont le nom contient « dtc »), "
               + m("-x") + " (s'arrêter au premier échec).", small)]))

    s.append(P("7. Exercice pour bien comprendre (5 minutes)", h))
    s.append(note(
        "1. Dans " + m("src/obd_protocol.py") + ", remplace " + m("raw = round(value) + 40") + " par " + m("+ 30") + ".<br/>"
        "2. Lance " + m("python -m pytest -v") + " : plusieurs tests de température passent en <b>FAILED</b>. Lis le message d'erreur.<br/>"
        "3. Remets " + m("+ 40") + " et relance : tout repasse en <b>PASSED</b>. Ou utilise " + m("git checkout -- src/obd_protocol.py") +
        " pour annuler ta modification avec Git.<br/>"
        "Tu viens de voir à quoi sert la non-régression : une erreur d'un seul chiffre est détectée en 0,1 seconde."))

    build(out, "Fiche code : test_obd_protocol.py", "Fiche code — tests/test_obd_protocol.py", s)


# ======================================================================
# Fiche 3 : src/ecu_simulator.py
# ======================================================================
def fiche_ecu_simulator(out):
    s = []
    s += [P("Fiche code : src/ecu_simulator.py", title),
          P("Le calculateur moteur (ECU) simulé, branché sur un bus CAN virtuel", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi sert ce fichier ?", h))
    s.append(P(
        "Il joue le rôle du <b>calculateur moteur d'une voiture</b>. Il garde en mémoire l'état du moteur (vitesse, régime, "
        "température), <b>écoute le bus CAN</b>, répond aux requêtes OBD-II de l'outil de diagnostic et <b>surveille la "
        "surchauffe</b>. Toutes les règles du protocole (format des trames, formules, codes défauts) viennent de "
        + m("obd_protocol.py") + " : ce fichier contient seulement le <b>comportement</b> du calculateur. "
        "En phase 2, ce même comportement sera réécrit en C++ sur l'ESP32 n°1."))

    s.append(P("2. Le chemin d'une requête dans l'ECU", h))
    s.append(table([
        ["Étape", "Qui ?", "Ce qui se passe"],
        ["1", "Outil de diagnostic", "Envoie " + m("02 01 0D 55 55 55 55 55") + " sur l'ID " + m("0x7DF") + " (« vitesse ? »)."],
        ["2", m("can.Notifier") + " (python-can)", "Un thread lit le bus en continu et appelle " + m("on_message_received(msg)") + "."],
        ["3", m("on_message_received()"), "Filtre : l'ID n'est pas " + m("0x7DF") + " ? La trame ne nous concerne pas, on l'ignore."],
        ["4", m("handle_request()"), "Décode la requête avec " + m("obd.parse_request()") + ", choisit la réponse selon le service et le PID."],
        ["5", m("obd.build_pid_response()"), "Fabrique " + m("03 41 0D 32 55 55 55 55") + " (50 km/h)."],
        ["6", m("bus.send()"), "Envoie la réponse sur l'ID " + m("0x7E8") + ". Si la réponse est " + m("None") + ", l'ECU se tait (REQ-07)."],
    ], [1.3 * cm, 4.4 * cm, 11.9 * cm]))

    s.append(P("3. Organisation du fichier", h))
    s.append(table([
        ["Partie", "Méthodes", "Rôle"],
        ["Création", m("__init__()"), "Crée l'ECU avec son bus et l'état initial du moteur : " + m("speed_kmh") + ", "
         + m("rpm") + ", " + m("coolant_temp_c") + ", " + m("dtcs") + " (liste des codes défauts), " + m("mil_on") + " (voyant)."],
        ["1. État du moteur", m("set_speed()") + ", " + m("set_rpm()") + ", " + m("set_coolant_temp()"),
         "Simulent les capteurs. Chaque nouvelle température déclenche " + m("_check_overheat()") + "."],
        ["2. Logique", m("handle_request()"), "Le cœur de l'ECU : 8 octets de requête en entrée, 8 octets de réponse (ou " + m("None") + ") en sortie. Pas de bus : facile à tester."],
        ["3. Bus CAN", m("on_message_received()") + ", " + m("start()") + ", " + m("stop()"), "Branchent la logique sur le bus python-can."],
        ["Démonstration", m("demo()"), "Un ECU et un testeur sur le même bus virtuel, avec un scénario complet."],
    ], [3.0 * cm, 5.6 * cm, 9.0 * cm]))

    s.append(P("4. Les décisions de handle_request()", h))
    s.append(table([
        ["Requête reçue", "Réponse de l'ECU", "Exigence"],
        ["Service 01, PID 0x0D / 0x0C / 0x05", "La valeur actuelle : " + m("41 0D 32") + ", " + m("41 0C 2E E0") + ", " + m("41 05 82"), "REQ-01, 02, 03"],
        ["Service 03", m("43") + " + nombre de DTC + les DTC, par ex. " + m("43 01 02 17"), "REQ-05"],
        ["Service 04", "Efface les DTC, éteint le MIL, répond " + m("44"), "REQ-06"],
        ["Service 01 avec un autre PID, autre service, trame invalide", "Rien (" + m("None") + ")", "REQ-07"],
    ], [6.2 * cm, 8.6 * cm, 2.8 * cm]))

    s.append(P("5. La surveillance de surchauffe (REQ-04)", h))
    s.append(table([
        ["Événement", "dtcs", "mil_on", "Explication"],
        ["Démarrage à 90 °C", m("[]"), m("False"), "Tout va bien."],
        [m("set_coolant_temp(110)"), m("[]"), m("False"), "110 °C n'est <b>pas</b> une surchauffe : la règle est « strictement au-dessus de 110 »."],
        [m("set_coolant_temp(115)"), m("[\"P0217\"]"), m("True"), "Surchauffe : le DTC est stocké, le voyant s'allume, un message " + m("WARNING") + " s'affiche."],
        [m("set_coolant_temp(120)"), m("[\"P0217\"]"), m("True"), "Le DTC est déjà là : il n'est pas ajouté deux fois."],
        ["Service 04 (effacement)", m("[]"), m("False"), "Le garagiste efface le défaut."],
        [m("set_coolant_temp(116)"), m("[\"P0217\"]"), m("True"), "Toujours trop chaud : le défaut revient à la mesure suivante, comme dans une vraie voiture."],
    ], [3.9 * cm, 2.3 * cm, 1.5 * cm, 9.9 * cm]))

    s.append(P("6. Le branchement sur python-can", h))
    s.append(code('''
bus = can.Bus(interface="virtual", channel="obd-demo")   # bus CAN simulé, dans le même programme
ecu = EngineEcu(bus, speed_kmh=50, rpm=3000, coolant_temp_c=90)
ecu.start()      # can.Notifier(bus, [ecu.on_message_received], timeout=0.1) : écoute en arrière-plan
...              # l'ECU répond tout seul aux requêtes
ecu.stop()       # arrête le thread d'écoute
bus.shutdown()   # ferme le bus
'''))
    s.append(Spacer(1, 3))
    s.append(P("Deux objets " + m("can.Bus") + " ouverts sur le même " + m("channel") + " virtuel se voient, comme deux calculateurs "
               "branchés sur le même câble. Une trame envoyée n'est pas reçue par celui qui l'envoie. "
               "Un " + m("can.Message") + " contient l'identifiant (" + m("arbitration_id") + "), les données (" + m("data")
               + ") et le type d'identifiant (" + m("is_extended_id=False") + " : 11 bits, comme en OBD-II).", small))

    s.append(P("7. Notions Python utilisées", h))
    s.append(table([
        ["Notion", "Où ?", "Explication"],
        [m("class") + ", " + m("self"), "EngineEcu", "Une <b>classe</b> regroupe des données (l'état du moteur) et les fonctions qui les utilisent (méthodes). " + m("self") + " désigne l'objet lui-même."],
        [m("_check_overheat"), "section 1", "Le " + m("_") + " au début du nom signifie « usage interne » : on ne l'appelle pas depuis l'extérieur."],
        [m("threading.Lock") + ", " + m("with"), m("self._lock"), "Le Notifier tourne dans un <b>autre thread</b>. Le verrou empêche de lire l'état pendant qu'un autre thread le modifie."],
        [m("try / except"), m("handle_request()"), "Une trame invalide lève " + m("ObdError") + " : on l'attrape et on ne répond rien, au lieu de planter l'ECU."],
        [m("dict"), m("values = {pid: …}"), "Associe chaque PID à sa valeur. " + m("pid not in values") + " détecte un PID non supporté."],
        [m("logging"), m("log.info(…)"), "Affiche les trames reçues et envoyées, avec un niveau (" + m("INFO") + ", " + m("WARNING") + ")."],
        [m("if __name__ == \"__main__\""), "fin du fichier", "La démo se lance seulement si on exécute le fichier, pas quand on l'importe dans les tests."],
    ], [3.9 * cm, 3.1 * cm, 10.6 * cm]))

    s.append(KeepTogether([P("8. Lancer la démonstration", h), code('''
python src/ecu_simulator.py

ECU     Requête  7DF : 02 01 0D 55 55 55 55 55
ECU     Réponse  7E8 : 03 41 0D 32 55 55 55 55        -> valeur décodée : 50
ECU     Surchauffe (115 °C) : DTC P0217 stocké, MIL allumé
ECU     Requête  7DF : 01 03 55 55 55 55 55 55
ECU     Réponse  7E8 : 04 43 01 02 17 55 55 55        -> DTC : ['P0217']
ECU     Requête  7DF : 02 01 42 55 55 55 55 55
ECU     Pas de réponse (requête non supportée)
''')]))

    s.append(P("9. Un bug rencontré pendant le développement", h))
    s.append(note(
        "Au début, " + m("EngineEcu") + " héritait de la classe " + m("can.Listener") + " de python-can. Or " + m("can.Listener")
        + " a déjà une méthode " + m("stop()") + ", que le Notifier appelle quand il s'arrête. Notre " + m("stop()")
        + " la <b>remplaçait</b> et rappelait le Notifier, qui rappelait " + m("stop()") + "… : une <b>récursion infinie</b> "
        "(" + m("RecursionError") + "). <b>Correction :</b> ne plus hériter de " + m("can.Listener") + " et donner directement la "
        "fonction " + m("self.on_message_received") + " au Notifier. <b>Leçon :</b> quand on hérite d'une classe, attention à ne pas "
        "écraser une de ses méthodes sans le vouloir.", TEAL, "#E8F4F5"))

    s.append(P("10. Limites (évolutions possibles)", h))
    s.append(P("• L'ECU répond seulement à l'adresse fonctionnelle " + m("0x7DF") + ", pas à l'adresse physique " + m("0x7E0") + ".<br/>"
               "• Le PID " + m("0x00") + " (liste des PIDs supportés), obligatoire dans SAE J1979, n'est pas géré.<br/>"
               "• Le bus " + m("virtual") + " fonctionne à l'intérieur d'un seul programme : l'ECU et le testeur tournent ensemble. "
               "Le vrai bus entre deux machines viendra en phase 2 avec les ESP32.", small))

    build(out, "Fiche code : ecu_simulator.py", "Fiche code — src/ecu_simulator.py", s)


# ======================================================================
# Fiche 4 : tests/test_ecu_simulator.py
# ======================================================================
def fiche_test_ecu_simulator(out):
    s = []
    s += [P("Fiche code : tests/test_ecu_simulator.py", title),
          P("Tester l'ECU simulé : sa logique seule, puis branché sur un bus CAN virtuel", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi sert ce fichier ?", h))
    s.append(P(
        "Il vérifie que l'ECU simulé se comporte comme le demande le cahier des charges. Les 21 tests sont rangés en "
        "<b>deux niveaux</b>, comme dans l'industrie :"))
    s.append(Spacer(1, 3))
    s.append(table([
        ["Niveau", "Ce qu'on teste", "Avantage", "Tests"],
        ["<b>A. Test unitaire</b>", m("handle_request()") + " et la surchauffe, <b>sans bus</b>.", "Très rapide, et en cas d'échec on sait exactement quelle règle est fausse.", "17"],
        ["<b>B. Test d'intégration</b>", "L'ECU <b>branché sur un bus CAN virtuel</b>, interrogé par un testeur.", "Vérifie aussi le thread d'écoute, l'identifiant 0x7E8 et le temps de réponse.", "4"],
    ], [3.4 * cm, 5.6 * cm, 7.3 * cm, 1.3 * cm]))

    s.append(P("2. Les fixtures pytest : préparer et ranger", h))
    s.append(P("Une <b>fixture</b> est une fonction qui prépare ce dont un test a besoin. Il suffit de mettre son nom en paramètre du test : "
               "pytest l'appelle automatiquement et donne le résultat au test."))
    s.append(Spacer(1, 3))
    s.append(code('''
@pytest.fixture
def bench():
    channel = f"test-{uuid.uuid4()}"                      # nom de canal unique pour chaque test
    ecu_bus = can.Bus(interface="virtual", channel=channel)
    tester_bus = can.Bus(interface="virtual", channel=channel)
    engine = EngineEcu(ecu_bus, speed_kmh=50, rpm=3000, coolant_temp_c=90)
    engine.start()
    yield engine, tester_bus      # <- le test s'exécute ici
    engine.stop()                 # <- rangement, même si le test a échoué
    ecu_bus.shutdown()
    tester_bus.shutdown()

def test_pid_non_supporte_aucune_reponse_en_200_ms(bench):    # pytest fournit « bench »
    engine, tester = bench
'''))
    s.append(Spacer(1, 3))
    s.append(P("• " + m("yield") + " coupe la fixture en deux : avant = <b>préparation</b> (setup), après = <b>rangement</b> (teardown).<br/>"
               "• " + m("uuid.uuid4()") + " génère un identifiant unique : chaque test a son propre bus, les tests ne se gênent pas.<br/>"
               "• La fixture " + m("ecu") + " est plus simple : un ECU avec " + m("bus=None") + ", suffisant pour la logique seule.<br/>"
               "• Depuis l'étape de l'outil de diagnostic, " + m("bench") + " est rangée dans " + m("tests/conftest.py")
               + ", pour être partagée avec " + m("test_diag_tester.py") + ".", small))

    s.append(P("3. Ce que vérifient les 21 tests", h))
    s.append(table([
        ["Groupe", "Tests", "Ce qui est vérifié", "Exigences"],
        ["Lecture des valeurs", "4", "Vitesse, régime, température ; la réponse suit l'état du moteur (120 km/h après " + m("set_speed(120)") + ").", "REQ-01 à 03"],
        ["Surchauffe et DTC", "8", "Aucun DTC au démarrage ; P0217 et MIL à 115 °C ; rien à 110 °C ; DTC stocké une seule fois ; "
         "ECU démarré déjà chaud ; service 03 ; service 04 ; retour du défaut si la surchauffe continue.", "REQ-04, 05, 06"],
        ["Requêtes ignorées", "5", "PID 0x42, PID 0x00, service 01 sans PID, service 09, trame invalide : réponse " + m("None") + ".", "REQ-07"],
        ["Sur le bus virtuel", "4", "Réponse sur 0x7E8 en moins de 100 ms ; silence pendant 200 ms pour un PID inconnu ; trame d'un autre "
         "ID ignorée ; scénario complet surchauffe → lecture → effacement.", "REQ-01, 04 à 07"],
    ], [3.1 * cm, 1.2 * cm, 10.7 * cm, 2.6 * cm]))

    s.append(KeepTogether([P("4. Un test décortiqué : le temps de réponse (REQ-01)", h), code('''
def test_reponse_sur_0x7E8_en_moins_de_100_ms(bench):
    engine, tester = bench
    start = time.perf_counter()                        # chronomètre précis
    send(tester, obd.build_request(0x01, 0x0D))        # « vitesse ? »
    reply = tester.recv(timeout=1.0)                   # attend au plus 1 s
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert reply is not None, "l'ECU n'a pas répondu"  # message affiché si le test échoue
    assert reply.arbitration_id == obd.ECU_RESPONSE_ID # bon identifiant : 0x7E8
    assert bytes(reply.data) == frame("03 41 0D 32 55 55 55 55")
    assert elapsed_ms < 100                            # critère de REQ-01
'''), Spacer(1, 3),
        P("<b>Tester un silence :</b> pour REQ-07, on vérifie " + m("tester.recv(timeout=0.2) is None") + " : si aucune trame n'arrive "
          "en 200 ms, " + m("recv") + " renvoie " + m("None") + ". C'est exactement le critère du cahier des charges.", small)]))

    s.append(P("5. Les valeurs limites", h))
    s.append(P("La règle de REQ-04 est « au-dessus de 110 °C ». L'erreur la plus fréquente est de confondre " + m("&gt;") + " et "
               + m("&gt;=") + ". On teste donc <b>juste à la limite</b> (110 °C : pas de défaut) et <b>juste au-dessus</b> (115 °C : défaut). "
               "Cette technique s'appelle l'<b>analyse des valeurs limites</b>. Elle fait partie des bases du test logiciel "
               "(programme ISTQB) et revient souvent en entretien pour un poste en validation."))

    s.append(P("6. Lancer les tests", h))
    s.append(code('''
python -m pytest -v                                  # tous les tests du projet (66)
python -m pytest -v tests/test_ecu_simulator.py      # seulement ceux de l'ECU (21)
python -m pytest -v -k surchauffe                    # seulement ceux dont le nom contient « surchauffe »
'''))

    s.append(P("7. Exercice (5 minutes)", h))
    s.append(note(
        "1. Dans " + m("src/ecu_simulator.py") + ", méthode " + m("_check_overheat()") + ", remplace " + m("&gt;") + " par " + m("&gt;=") + ".<br/>"
        "2. Lance " + m("python -m pytest -v -k 110") + " : le test " + m("test_110_degres_n_est_pas_une_surchauffe") + " passe en <b>FAILED</b>.<br/>"
        "3. Annule ta modification avec Git : " + m("git checkout -- src/ecu_simulator.py") + ", puis relance : <b>PASSED</b>.<br/>"
        "Le test de valeur limite a attrapé une erreur d'un seul caractère."))

    build(out, "Fiche code : test_ecu_simulator.py", "Fiche code — tests/test_ecu_simulator.py", s)


# ======================================================================
# Fiche 5 : src/diag_tester.py
# ======================================================================
def fiche_diag_tester(out):
    s = []
    s += [P("Fiche code : src/diag_tester.py", title),
          P("L'outil de diagnostic : la « valise » du garagiste, en Python", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi sert ce fichier ?", h))
    s.append(P(
        "C'est l'<b>outil de diagnostic</b> : il envoie des requêtes OBD-II sur le bus CAN (ID " + m("0x7DF") + "), attend la "
        "réponse de l'ECU (ID " + m("0x7E8") + ") et la transforme en valeurs lisibles : 50 km/h, 3000 tr/min, " + m("['P0217']")
        + ". Il sert de deux façons : <b>à la main</b>, avec un menu dans le terminal, et <b>en automatique</b>, car le banc de "
        "tests l'utilise pour vérifier les exigences. Il ne connaît que le bus : il ne sait pas si l'ECU en face est simulé "
        "ou réel. C'est ce qui permettra de le réutiliser tel quel en phase 2."))

    s.append(P("2. Le vrai problème : attendre LA bonne réponse", h))
    s.append(P("Sur un vrai bus CAN, beaucoup de trames circulent : d'autres calculateurs, des réponses en retard, des trames "
               "abîmées. L'outil ne peut pas prendre « la prochaine trame reçue ». La méthode " + m("request()") + " suit donc "
               "4 étapes :"))
    s.append(Spacer(1, 3))
    s.append(table([
        ["Étape", "Code", "Pourquoi"],
        ["1. Vider", m("self._flush()"), "Jette les trames déjà reçues, pour ne pas lire une vieille réponse."],
        ["2. Envoyer", m("self.bus.send(…)"), "Envoie la requête sur " + m("0x7DF") + " et démarre le chronomètre."],
        ["3. Attendre", m("while (remaining := …) &gt; 0"), "Lit les trames jusqu'à la fin du délai (200 ms par défaut)."],
        ["4. Trier", m("_is_answer(msg, service, pid)"), "Garde seulement la trame qui répond à <b>notre</b> requête, et ignore les autres."],
    ], [2.2 * cm, 5.6 * cm, 9.8 * cm]))
    s.append(Spacer(1, 3))
    s.append(P("Les 5 contrôles de " + m("_is_answer()") + " : l'identifiant est " + m("0x7E8") + " ; il fait 11 bits, pas 29 ; "
               "la trame est bien formée ; c'est une réponse au <b>même service</b> ; pour le service 01, au <b>même PID</b>. "
               "Si un contrôle échoue, la trame est ignorée et l'outil continue d'attendre.", small))

    s.append(P("3. Organisation du fichier", h))
    s.append(table([
        ["Partie", "Éléments", "Rôle"],
        ["Erreur", m("NoResponseError"), "Exception levée quand l'ECU ne répond pas alors qu'on attendait une réponse."],
        ["1. Requête", m("request()") + ", " + m("_flush()") + ", " + m("_is_answer()"), "Envoyer une requête et récupérer la bonne réponse (ou " + m("None") + ")."],
        ["2. Lectures", m("read_speed()") + ", " + m("read_rpm()") + ", " + m("read_coolant_temp()") + ", "
         + m("read_dtcs()") + ", " + m("clear_dtcs()"), "Une fonction simple par action du garagiste. Elles renvoient directement la valeur décodée."],
        ["3. Programme", m("main()") + ", " + m("run_menu()") + ", " + m("run_demo()"), "Options de la ligne de commande, menu interactif, démonstration automatique."],
    ], [2.4 * cm, 7.0 * cm, 8.2 * cm]))

    s.append(P("4. Deux façons de dire « pas de réponse »", h))
    s.append(table([
        ["Méthode", "Pas de réponse →", "Pourquoi ce choix ?"],
        [m("request()"), m("None"), "Le silence peut être <b>normal</b> : pour un PID non supporté, l'ECU doit se taire (REQ-07). Le test vérifie " + m("is None") + "."],
        [m("read_speed()") + "…", m("NoResponseError"), "Ici, on <b>attend</b> une valeur. Renvoyer " + m("None") + " ferait planter le code plus loin, avec un message peu clair. L'exception dit tout de suite ce qui ne va pas."],
    ], [3.2 * cm, 3.2 * cm, 11.2 * cm]))

    s.append(KeepTogether([P("5. Utilisation en ligne de commande", h), code('''
python src/diag_tester.py              # menu interactif, avec un ECU simulé sur le bus virtuel
python src/diag_tester.py --demo       # scénario automatique
python src/diag_tester.py --demo -v    # idem, en affichant chaque trame et son temps de réponse

Vitesse : 50 km/h | Régime : 3000 tr/min | Température : 90 °C
-- Le moteur chauffe à 115 °C --
Température : 115 °C | Codes défauts : ['P0217'] | MIL : allumé
-- Le garagiste répare, puis efface le défaut --
Codes défauts : [] | MIL : éteint
''')]))

    s.append(P("6. Vers la phase 2 (vrai bus CAN)", h))
    s.append(P("Les options " + m("--interface") + " et " + m("--channel") + " choisissent le bus python-can. Avec " + m("virtual")
               + " (par défaut), le programme branche un ECU simulé sur le bus. Avec une autre interface, il n'y a pas d'ECU simulé : "
               "l'outil parle au vrai bus. <b>Plan pour la phase 2 :</b> l'ESP32 n°2 jouera le rôle de passerelle USB ↔ CAN avec "
               "le protocole texte <b>slcan</b> (Lawicel), que python-can sait déjà utiliser. La même commande "
               + m("python src/diag_tester.py --interface slcan --channel COM5") + " interrogera alors le vrai ECU, sans changer "
               "une ligne de " + m("DiagTester") + ". Le firmware de cette passerelle reste à écrire."))

    s.append(KeepTogether([P("7. Notions Python utilisées", h), table([
        ["Notion", "Où ?", "Explication"],
        [m("while (x := …) &gt; 0"), m("request()"), "L'<b>opérateur morse</b> " + m(":=") + " calcule une valeur, la range dans " + m("remaining") + " et la compare, en une seule ligne."],
        [m("@staticmethod"), m("_is_answer()"), "Méthode qui n'utilise pas " + m("self") + " : elle ne dépend que de ses paramètres."],
        [m("argparse"), m("main()"), "Lit les options de la ligne de commande et génère l'aide : " + m("python src/diag_tester.py -h") + "."],
        [m("dict") + " de " + m("lambda"), m("run_menu()"), "Une <b>table de dispatch</b> : chaque choix (« 1 », « 2 »…) est associé à une petite fonction. Pas de longue suite de " + m("if/elif") + "."],
        [m("ask=input"), m("run_menu()") + ", " + m("main()"), "La fonction qui lit le clavier est un <b>paramètre</b>. Les tests la remplacent par une liste de réponses : c'est l'<b>injection de dépendance</b>."],
        [m("f\"{x:g}\""), "affichage", "Format « général » : 50.0 s'affiche « 50 », et 4500.5 s'affiche « 4500.5 »."],
        [m("import") + " dans une fonction", m("main()"), m("ecu_simulator") + " est importé seulement si on utilise le bus virtuel. Sur un vrai bus, il n'est pas chargé."],
    ], [3.6 * cm, 3.2 * cm, 10.8 * cm])]))

    s.append(P("8. Limites (évolutions possibles)", h))
    s.append(P("• Un seul ECU écouté (" + m("0x7E8") + "). Une vraie voiture peut répondre avec plusieurs calculateurs (" + m("0x7E8")
               + " à " + m("0x7EF") + ").<br/>"
               "• Réponses en trame unique seulement (comme " + m("obd_protocol.py") + ") : pas de lecture du numéro VIN (service 09), "
               "qui demande plusieurs trames.", small))

    build(out, "Fiche code : diag_tester.py", "Fiche code — src/diag_tester.py", s)


# ======================================================================
# Fiche 6 : tests/test_diag_tester.py et tests/conftest.py
# ======================================================================
def fiche_test_diag_tester(out):
    s = []
    s += [P("Fiche code : tests/test_diag_tester.py et tests/conftest.py", title),
          P("Tester l'outil de diagnostic : face à l'ECU, face à un faux bus, et en ligne de commande", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi servent ces fichiers ?", h))
    s.append(P(m("test_diag_tester.py") + " contient 13 tests de l'outil de diagnostic, rangés en trois groupes. "
               + m("conftest.py") + " contient les <b>fixtures partagées</b> : le banc de test (ECU + bus) sert maintenant à "
               "deux fichiers de tests, on l'écrit donc une seule fois."))
    s.append(Spacer(1, 3))
    s.append(table([
        ["Groupe", "Tests", "Ce qui est vérifié", "Exigences"],
        ["A. Face à l'ECU simulé", "7", "Lecture des 3 valeurs ; valeurs qui suivent le moteur (130 km/h, 4500,5 tr/min, −10 °C) ; temps de "
         "réponse &lt; 100 ms ; lecture puis effacement de P0217 ; silence de 200 ms pour le PID 0x42 ; " + m("NoResponseError")
         + " pour un PID inconnu, et quand aucun ECU n'est branché.", "REQ-01 à 07"],
        ["B. Face à un faux bus", "4", "La requête part bien sur 0x7DF ; l'outil trie 6 trames et garde la bonne ; il renvoie " + m("None")
         + " s'il n'y a que de mauvaises trames ; il vide une vieille réponse avant d'envoyer.", "—"],
        ["C. Ligne de commande", "2", "La démo et le menu (avec des choix simulés) affichent les bons résultats.", "—"],
    ], [3.4 * cm, 1.2 * cm, 10.6 * cm, 2.4 * cm]))

    s.append(P("2. conftest.py : des fixtures qui s'enchaînent", h))
    s.append(code('''
# tests/conftest.py  (lu automatiquement par pytest, pas besoin de l'importer)
@pytest.fixture
def bench():                      # ECU simulé + bus du testeur, sur un canal virtuel unique
    ...
    yield engine, tester_bus
    ...                           # rangement : arrêt de l'ECU, fermeture des bus

@pytest.fixture
def diag(bench):                  # une fixture peut utiliser une autre fixture
    engine, tester_bus = bench
    return engine, DiagTester(tester_bus)

# tests/test_diag_tester.py
def test_lecture_des_trois_valeurs(diag):      # pytest prépare bench, puis diag
    ecu, tester = diag
    assert tester.read_speed() == 50
'''))

    s.append(P("3. Le faux bus (FakeBus) : un « bouchon » de test", h))
    s.append(P("Avec le vrai ECU simulé, impossible de tester une situation comme « une trame d'un autre calculateur arrive juste "
               "avant la bonne réponse ». On crée donc un <b>faux bus</b> qui renvoie des trames choisies à l'avance. En test logiciel, "
               "ça s'appelle un <b>bouchon</b> (<i>stub</i>), une sorte de <b>doublure de test</b> (<i>test double</i>). "
               + m("DiagTester") + " utilise seulement " + m("send()") + " et " + m("recv()") + " : un objet qui a ces deux méthodes "
               "lui suffit, même s'il n'hérite pas de " + m("can.BusABC") + ". C'est le <b>duck typing</b> de Python : "
               "« si ça marche comme un bus, c'est un bus »."))

    s.append(KeepTogether([P("4. Un test décortiqué : le tri des trames", h), code('''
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
'''), Spacer(1, 3),
        P("Chaque mauvaise trame correspond à un des 5 contrôles de " + m("_is_answer()") + ". Les mauvaises trames annoncent "
          "99 km/h (" + m("0x63") + ") : si l'outil en gardait une par erreur, le test échouerait avec « 99 != 50 ».", small)]))

    s.append(P("5. Tester un programme interactif", h))
    s.append(code('''
def test_menu(capsys):
    choices = iter(["1", "6", "4", "5", "4", "x", "q"])          # ce que « taperait » l'utilisateur
    diag_tester.main(["--channel", "test-menu"], ask=lambda prompt: next(choices))
    output = capsys.readouterr().out                             # tout ce qui a été affiché
    assert "Codes défauts: ['P0217']" in output
'''))
    s.append(Spacer(1, 3))
    s.append(P("• " + m("ask=…") + " remplace " + m("input()") + " : au lieu d'attendre le clavier, le menu reçoit les choix de la liste.<br/>"
               "• " + m("capsys") + " est une fixture fournie par pytest : elle capture ce que le programme affiche avec " + m("print()") + ".<br/>"
               "• " + m("main([\"--demo\", …])") + " : on donne les options comme une liste, sans passer par le terminal.", small))

    s.append(KeepTogether([P("6. Lancer les tests et exercice", h), code('''
python -m pytest -v                              # tout le projet : 79 tests
python -m pytest -v tests/test_diag_tester.py    # l'outil de diagnostic : 13 tests
'''), Spacer(1, 4), note(
        "<b>Exercice (5 minutes)</b><br/>"
        "1. Dans " + m("src/diag_tester.py") + ", méthode " + m("_is_answer()") + ", supprime les 2 lignes qui vérifient le PID "
        "(" + m("if service == obd.SERVICE_CURRENT_DATA and …") + " et le " + m("return False") + " qui suit).<br/>"
        "2. Lance " + m("python -m pytest -v -k ignore") + " : le test échoue, l'outil a pris le régime moteur pour la vitesse.<br/>"
        "3. Annule avec " + m("git checkout -- src/diag_tester.py") + " et relance : <b>PASSED</b>.")]))

    build(out, "Fiche code : test_diag_tester.py", "Fiche code — tests/test_diag_tester.py", s)


# ======================================================================
# Fiche 7 : tests/test_requirements.py et tests/requirements_catalog.py
# ======================================================================
def fiche_test_requirements(out):
    s = []
    s += [P("Fiche code : tests/test_requirements.py et requirements_catalog.py", title),
          P("Les tests de validation : prouver que l'ECU respecte chaque exigence du cahier des charges", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi servent ces fichiers ?", h))
    s.append(P("Jusqu'ici, chaque fichier de code avait ses tests <b>unitaires</b> : ils vérifient que le code fait ce que le "
               "développeur a voulu. Les tests de <b>validation</b> répondent à une autre question : <b>le produit fait-il ce que "
               "le client a demandé ?</b> Chaque test est rattaché à une exigence du cahier des charges (REQ-01 à REQ-07). "
               "C'est la partie droite du <b>cycle en V</b>, et le cœur du métier d'ingénieur validation."))
    s.append(Spacer(1, 3))
    s.append(table([
        ["", "Tests unitaires (étapes précédentes)", "Tests de validation (ce fichier)"],
        ["Question", "Le code est-il juste ?", "Le produit respecte-t-il le cahier des charges ?"],
        ["Point de vue", "Développeur : on connaît le code (« boîte blanche »).", "Client / validation : on ne regarde que les entrées et sorties (« boîte noire »)."],
        ["Accès à l'ECU", "Direct : " + m("ecu.handle_request(…)"), "Seulement par le bus CAN, avec l'outil de diagnostic. Exception : le voyant " + m("mil_on") + ", comme on regarderait la LED en phase 2."],
        ["Rattachement", "À une fonction du code", "À une exigence : " + m("@requirement(\"REQ-04\")")],
        ["Réutilisation en phase 2", "Non (le code ESP32 sera en C++)", "<b>Oui</b> : les mêmes tests, sur le vrai bus, contre le vrai ECU."],
    ], [3.0 * cm, 6.6 * cm, 8.0 * cm]))

    s.append(P("2. requirements_catalog.py : le cahier des charges en un seul endroit", h))
    s.append(code('''
REQUIREMENTS = {
    "REQ-01": ("L'ECU répond au service 01, PID 0x0D (vitesse).",                 # l'exigence
               "Réponse 41 0D sur l'ID 0x7E8 en moins de 100 ms, valeur correcte."),  # le critère
    ...
    "REQ-07": ("Un PID non supporté est ignoré (SAE J1979).",
               "Aucune réponse dans un délai de 200 ms."),
}
'''))
    s.append(Spacer(1, 3))
    s.append(P("Un dictionnaire : la clé est l'identifiant, la valeur est un <b>tuple</b> (exigence, critère). Les tests, le contrôle "
               "des marqueurs et le rapport lisent tous cette même source. Si une exigence change, on la modifie à un seul endroit.", small))

    s.append(P("3. Le marqueur @requirement", h))
    s.append(code('''
requirement = pytest.mark.requirement          # raccourci

@requirement("REQ-01")                        # ce test vérifie REQ-01
@pytest.mark.parametrize("speed", [0, 50, 255])
def test_req01_vitesse_en_moins_de_100_ms(diag, speed):
    """Réponse 41 0D sur 0x7E8 en moins de 100 ms, valeur correcte."""
    ecu, tester = diag
    ecu.set_speed(speed)                      # on règle le « capteur »
    assert tester.read_speed() == speed       # on lit par le bus, comme un garagiste
    assert tester.last_response_ms < 100      # critère de temps de REQ-01
'''))
    s.append(Spacer(1, 3))
    s.append(P("Un <b>marqueur</b> est une étiquette que pytest garde avec le test. Il ne change pas l'exécution, mais le plugin de "
               "rapport le lit pour savoir quelle exigence chaque test vérifie. La <b>docstring</b> (le texte entre " + m('"""')
               + ") rappelle le critère : elle apparaît dans le rapport HTML.", small))

    s.append(P("4. Les 17 tests de validation", h))
    s.append(table([
        ["Exigence", "Test", "Cas testés", "Pourquoi ces cas ?"],
        ["REQ-01", m("test_req01_vitesse_en_moins_de_100_ms"), "0, 50, 255 km/h", "Minimum, valeur typique, maximum d'un octet."],
        ["REQ-02", m("test_req02_regime_moteur"), "0, 800, 3000, 16383,75 tr/min", "16383,75 = (255×256+255)/4, la plus grande valeur codable."],
        ["REQ-03", m("test_req03_temperature_liquide"), "−40, 90, 215 °C", "Les deux bornes de la formule A − 40, et une valeur normale."],
        ["REQ-04", m("test_req04_surchauffe_a_115_degres") + "<br/>" + m("test_req04_pas_de_surchauffe_a_110_degres"), "115 °C et 110 °C", "<b>Valeur limite</b> : juste au-dessus et juste au seuil."],
        ["REQ-05", m("test_req05_service_03_renvoie_43_01_02_17"), "P0217 présent", "On vérifie les octets bruts " + m("43 01 02 17") + ", mot pour mot."],
        ["REQ-06", m("test_req06_service_04_efface_dtc_et_mil"), "Effacement après surchauffe", "Réponse " + m("44") + ", plus de DTC, MIL éteint."],
        ["REQ-07", m("test_req07_pid_non_supporte_aucune_reponse"), "PID 0x00, 0x42, 0xA6", "Trois PIDs que notre ECU ne gère pas : silence attendu."],
    ], [1.6 * cm, 6.4 * cm, 3.8 * cm, 5.8 * cm]))

    s.append(KeepTogether([P("5. Lancer les tests de validation", h), code('''
python -m pytest -v tests/test_requirements.py     # seulement les 17 tests de validation
python -m pytest -v -m requirement                 # tous les tests qui ont le marqueur « requirement »
python -m pytest --rapport                         # tout le projet + rapport + matrice de traçabilité
''')]))

    s.append(P("6. Bonnes pratiques appliquées", h))
    s.append(note(
        "• <b>Un test = un comportement</b>, avec un nom qui dit ce qu'il vérifie et l'exigence qu'il couvre (" + m("test_req04_…") + ").<br/>"
        "• <b>Chaque exigence a au moins un test.</b> Sinon, le rapport l'affiche « NON COUVERTE ».<br/>"
        "• <b>Les valeurs attendues viennent du cahier des charges</b> (" + m("43 01 02 17") + ", 100 ms, 200 ms), pas du code.<br/>"
        "• <b>Indépendance</b> : chaque test reçoit un ECU neuf (fixture " + m("diag") + ") ; l'ordre des tests n'a pas d'importance.",
        TEAL, "#E8F4F5"))

    build(out, "Fiche code : test_requirements.py", "Fiche code — tests/test_requirements.py", s)


# ======================================================================
# Fiche 8 : tests/requirement_report.py (+ conftest.py, pyproject.toml)
# ======================================================================
def fiche_rapport_validation(out):
    s = []
    s += [P("Fiche code : tests/requirement_report.py", title),
          P("Le rapport de validation et la matrice de traçabilité, générés automatiquement", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi sert ce fichier ?", h))
    s.append(P("C'est un <b>plugin pytest</b> : du code qui s'ajoute à pytest pour changer son comportement. Avec l'option "
               + m("--rapport") + ", il observe l'exécution des tests et produit deux documents :"))
    s.append(Spacer(1, 3))
    s.append(table([
        ["Fichier produit", "Contenu", "Versionné avec Git ?"],
        [m("docs/traceability.md"), "La <b>matrice de traçabilité</b> : chaque exigence, ses tests et son verdict. Lisible directement sur GitHub et GitLab.",
         "<b>Oui.</b> Elle ne contient ni date ni durée : elle change seulement si un résultat change. L'historique Git montre donc quand une exigence a été validée."],
        [m("reports/rapport_exigences.html"), "Le <b>rapport de test</b> détaillé : date, versions, durée et message d'erreur de chaque test.",
         "<b>Non</b> (" + m("reports/") + " est dans " + m(".gitignore") + "). Il change à chaque exécution : on le régénère quand on en a besoin."],
    ], [4.6 * cm, 6.5 * cm, 6.5 * cm]))

    s.append(P("2. Comment le plugin s'active", h))
    s.append(code('''
# tests/conftest.py
def pytest_addoption(parser):                       # ajoute l'option --rapport à pytest
    parser.addoption("--rapport", action="store_true", help="…")

def pytest_configure(config):                       # au démarrage de pytest
    if config.getoption("--rapport"):
        config.pluginmanager.register(RequirementReport(config.rootpath), "requirement-report")
'''))

    s.append(P("3. Les hooks : pytest prévient le plugin à chaque étape", h))
    s.append(P("Un <b>hook</b> (crochet) est une méthode avec un nom précis. pytest l'appelle automatiquement au bon moment."))
    s.append(Spacer(1, 3))
    s.append(table([
        ["Moment", "Hook", "Ce que fait le plugin"],
        ["1. Les tests sont trouvés", m("pytest_collection_finish(session)"), "Lit le marqueur " + m("requirement") + " de chaque test et le note dans " + m("self.tests") + "."],
        ["2. Un test vient de s'exécuter", m("pytest_runtest_logreport(report)"), "Note le résultat (réussi, échoué, ignoré), la durée et le message d'erreur."],
        ["3. Tous les tests sont finis", m("pytest_sessionfinish(session)"), "Calcule le verdict de chaque exigence et écrit les deux fichiers."],
        ["4. Affichage du bilan", m("pytest_terminal_summary(…)"), "Affiche le tableau « Validation du cahier des charges » dans le terminal."],
    ], [3.8 * cm, 5.6 * cm, 8.2 * cm]))

    s.append(P("4. Les règles de verdict (méthode requirement_rows)", h))
    s.append(table([
        ["Situation", "Verdict", "Signification"],
        ["Aucun test ne porte cette exigence", "NON COUVERTE", "Trou dans la validation : il faut écrire un test."],
        ["Au moins un test a échoué", "ÉCHEC", "L'ECU ne respecte pas l'exigence : c'est un défaut à corriger."],
        ["Tous les tests ont réussi", "VALIDÉE", "L'exigence est prouvée par les tests, à ce niveau (SIL)."],
        ["Tests ignorés ou non lancés", "NON EXÉCUTÉE", "On ne peut pas conclure : relancer tous les tests."],
    ], [5.4 * cm, 3.4 * cm, 8.8 * cm]))

    s.append(KeepTogether([P("5. Ce qu'on voit dans le terminal", h), code('''
python -m pytest --rapport
...
====================== Validation du cahier des charges ======================
REQ-01  VALIDÉE       3/3 tests   L'ECU répond au service 01, PID 0x0D (vitesse).
REQ-04  VALIDÉE       2/2 tests   Au-dessus de 110 °C, l'ECU enregistre le DTC P0217 et allume le MIL.
...
Bilan : 7/7 exigences validées
Matrice  : docs/traceability.md
Rapport  : reports/rapport_exigences.html
''')]))

    s.append(P("6. Deux protections contre les erreurs de frappe", h))
    s.append(table([
        ["Erreur", "Protection", "Message affiché"],
        [m("@pytest.mark.requirment(…)") + " (faute dans le nom)", m("--strict-markers") + " dans " + m("pyproject.toml") + ", avec la liste des marqueurs autorisés.",
         m("'requirment' not found in `markers`")],
        [m("@requirement(\"REQ-99\")") + " (exigence inconnue)", m("pytest_collection_modifyitems") + " dans " + m("conftest.py") + " compare avec " + m("REQUIREMENTS") + ".",
         m("exigence inconnue ('REQ-99',)")],
    ], [4.6 * cm, 6.5 * cm, 6.5 * cm]))
    s.append(Spacer(1, 3))
    s.append(P("Sans ces protections, un test mal étiqueté serait exécuté mais <b>ne compterait pour aucune exigence</b>, et personne ne "
               "le verrait. En validation, une erreur silencieuse est pire qu'une erreur visible.", small))

    s.append(P("7. Pour aller plus loin : le format JUnit XML", h))
    s.append(P("Les outils d'intégration continue (Jenkins, GitLab CI, GitHub Actions) lisent un format standard, intégré à pytest : "
               + m("python -m pytest --junitxml=reports/junit.xml") + ". On peut combiner les deux options : "
               + m("python -m pytest --rapport --junitxml=reports/junit.xml") + "."))

    s.append(P("8. Exercice (5 minutes) : voir un échec dans le rapport", h))
    s.append(note(
        "1. Dans " + m("src/ecu_simulator.py") + ", méthode " + m("_check_overheat()") + ", remplace " + m("&gt;") + " par " + m("&gt;=") + ".<br/>"
        "2. Lance " + m("python -m pytest --rapport tests/test_requirements.py") + " : le terminal affiche " + m("REQ-04  ÉCHEC  1/2 tests") + ".<br/>"
        "3. Ouvre " + m("reports/rapport_exigences.html") + " dans ton navigateur : le test en échec et son message " + m("assert ['P0217'] == []") + " sont en rouge.<br/>"
        "4. Annule avec " + m("git checkout -- src/ecu_simulator.py") + ", puis relance " + m("python -m pytest --rapport") + " : 7/7 exigences validées.<br/>"
        "Attention : à l'étape 2, " + m("docs/traceability.md") + " affiche « ÉCHEC ». L'étape 4 la remet à jour : ne la commite pas entre les deux."))

    build(out, "Fiche code : requirement_report.py", "Fiche code — tests/requirement_report.py", s)


# ======================================================================
# Fiche 9 : .github/workflows/tests.yml et .gitlab-ci.yml
# ======================================================================
def fiche_integration_continue(out):
    s = []
    s += [P("Fiche code : .github/workflows/tests.yml et .gitlab-ci.yml", title),
          P("L'intégration continue : les tests se lancent tout seuls à chaque git push", sub),
          Spacer(1, 4)]

    s.append(P("1. À quoi servent ces fichiers ?", h))
    s.append(P("Jusqu'ici, les tests tournaient seulement sur ton PC, quand tu pensais à les lancer. Avec l'<b>intégration continue</b> "
               "(CI, <i>Continuous Integration</i>), GitHub et GitLab lancent <b>automatiquement</b> les 96 tests sur des machines neuves "
               "à chaque " + m("git push") + ". Résultat : une coche verte ou une croix rouge sur chaque commit, et un "
               "<b>badge</b> dans le README. Ça règle le problème du « ça marche sur ma machine » : si les tests passent sur une machine "
               "vierge, le projet s'installe vraiment avec " + m("requirements.txt") + ". Dans l'automobile, chaque modification du "
               "logiciel d'un calculateur passe ainsi par un banc de tests automatique avant d'être acceptée."))

    s.append(P("2. Ce qui se passe après un git push", h))
    s.append(table([
        ["Étape", "Où ?", "Ce qui se passe"],
        ["1", "Ton PC", m("git push origin main") + " envoie tes commits."],
        ["2", "GitHub", "Voit le fichier " + m(".github/workflows/tests.yml") + " et démarre 4 machines virtuelles (la « matrice »)."],
        ["3", "Chaque machine", "Récupère le code, installe Python et les dépendances, lance les tests, vérifie la matrice de traçabilité."],
        ["4", "Onglet Actions", "Affiche le résultat (vert ou rouge) de chaque machine, le résumé avec la matrice, et le rapport à télécharger."],
        ["5", "README", "Le badge « Tests passing » (vert) ou « failing » (rouge) se met à jour. GitHub t'envoie un e-mail en cas d'échec."],
    ], [1.3 * cm, 3.0 * cm, 13.3 * cm]))

    s.append(P("3. Le fichier GitHub Actions, ligne par ligne", h))
    s.append(table([
        ["Clé YAML", "Valeur dans le projet", "Signification"],
        [m("on:"), m("push") + ", " + m("pull_request") + ", " + m("workflow_dispatch"), "<b>Quand</b> lancer : à chaque push, à chaque pull request, ou à la main avec le bouton « Run workflow »."],
        [m("runs-on:"), m("ubuntu-latest") + ", " + m("windows-latest"), "Le <b>système</b> de la machine virtuelle."],
        [m("strategy: matrix:"), "2 systèmes × 2 versions de Python", "La <b>matrice</b> : GitHub lance une machine par combinaison, soit 4 exécutions. " + m("3.x") + " = la dernière version stable."],
        [m("fail-fast: false"), "", "Si une machine échoue, les autres continuent : on voit toutes les combinaisons qui posent problème."],
        [m("env: PYTHONUTF8"), m("\"1\""), "Force l'UTF-8 pour que les accents et « °C » s'affichent bien, même sous Windows."],
        [m("uses:"), m("actions/checkout@v4") + "…", "Utilise une <b>action</b> toute faite : récupérer le code, installer Python, conserver un fichier."],
        [m("run:"), m("python -m pytest -v --rapport …"), "Lance une <b>commande</b>, exactement comme dans ton terminal."],
        [m("if: always()"), "3 dernières étapes", "Exécute l'étape <b>même si les tests ont échoué</b> : c'est justement là qu'on a besoin du rapport."],
    ], [3.4 * cm, 5.4 * cm, 8.8 * cm]))

    s.append(P("4. Les étapes de chaque machine", h))
    s.append(table([
        ["Étape (name)", "Rôle"],
        ["Récupérer le code", "Télécharge le dépôt sur la machine neuve."],
        ["Installer Python", "Installe la bonne version, avec un cache pour que " + m("pip") + " aille plus vite la fois suivante."],
        ["Installer les dépendances", m("pip install -r requirements.txt") + " : seulement python-can et pytest (" + m("reportlab") + ", qui sert aux PDF, est dans " + m("requirements-docs.txt") + ")."],
        ["Lancer les 96 tests + rapport", m("--rapport") + " produit la matrice et le rapport HTML ; " + m("--junitxml") + " produit le format standard des outils de CI."],
        ["Vérifier la matrice", m("git diff --exit-code docs/traceability.md") + " échoue si la matrice générée est différente de celle du dépôt, par exemple si tu as oublié de la régénérer avant de commiter."],
        ["Afficher la matrice", "Copie la matrice dans le <b>résumé</b> de l'exécution, visible directement dans l'onglet Actions."],
        ["Conserver le rapport", "Garde le dossier " + m("reports/") + " (HTML + JUnit XML), téléchargeable depuis la page de l'exécution."],
    ], [4.4 * cm, 13.2 * cm]))

    s.append(KeepTogether([P("5. Le même travail sur GitLab : .gitlab-ci.yml", h), table([
        ["Idée", "GitHub Actions", "GitLab CI"],
        ["Emplacement", m(".github/workflows/tests.yml"), m(".gitlab-ci.yml") + " (à la racine)"],
        ["Machine", m("runs-on: ubuntu-latest"), m("image: python:3.13") + " (un conteneur Docker où Python est déjà installé)"],
        ["Commandes", m("steps:") + " avec " + m("run:"), m("script:") + " (une liste de commandes)"],
        ["Fichiers à garder", m("actions/upload-artifact"), m("artifacts:") + " avec " + m("when: always")],
        ["Résultats des tests", "Résumé de l'exécution", m("reports: junit:") + " : GitLab affiche chaque test dans l'onglet « Tests » du pipeline"],
        ["Où voir", "Onglet <b>Actions</b>", "Menu <b>Build &gt; Pipelines</b>"],
    ], [3.2 * cm, 5.6 * cm, 8.8 * cm])]))
    s.append(Spacer(1, 3))
    s.append(P("Sur GitLab.com, un compte récent peut devoir <b>vérifier son identité</b> avant d'utiliser les machines gratuites. "
               "Si le pipeline reste bloqué avec un message à ce sujet, suis les instructions affichées par GitLab.", small))

    s.append(P("6. Les badges du README", h))
    s.append(code('''
[![Tests](https://github.com/<compte>/diagnostic-can/actions/workflows/tests.yml/badge.svg)](…)
[![pipeline](https://gitlab.com/<compte>/diagnostic-can/badges/main/pipeline.svg)](…)
       image du badge (état de la dernière exécution) --^                 lien au clic --^
'''))
    s.append(Spacer(1, 3))
    s.append(P("Chaque badge est une petite image fabriquée par GitHub ou GitLab, avec l'état de la dernière exécution. "
               "C'est la première chose qu'un recruteur voit en ouvrant le dépôt : un badge vert prouve que le projet est testé.", small))

    s.append(P("7. Exercice (10 minutes) : voir la CI attraper une erreur", h))
    s.append(note(
        "1. Crée une branche : " + m("git checkout -b test-ci") + ". Dans " + m("src/ecu_simulator.py") + ", remplace " + m("&gt;") + " par " + m("&gt;=") + " dans " + m("_check_overheat()") + ".<br/>"
        "2. " + m("git commit -am \"Test CI : erreur volontaire\"") + " puis " + m("git push origin test-ci") + ".<br/>"
        "3. Sur GitHub, onglet <b>Actions</b> : les 4 machines passent au rouge. Clique sur une exécution : le résumé montre REQ-04 en ÉCHEC.<br/>"
        "4. Reviens sur main et supprime la branche : " + m("git checkout main") + ", " + m("git branch -D test-ci") + ", " + m("git push origin --delete test-ci") + ".<br/>"
        "C'est exactement ce que fait une équipe automobile : aucune modification n'est acceptée si le banc de tests est rouge."))

    build(out, "Fiche code : intégration continue", "Fiche code — intégration continue (GitHub Actions, GitLab CI)", s)


if __name__ == "__main__":
    out_dir = Path(__file__).parent / "fiches"
    out_dir.mkdir(exist_ok=True)
    fiche_obd_protocol(out_dir / "Fiche_obd_protocol.pdf")
    fiche_test_obd_protocol(out_dir / "Fiche_test_obd_protocol.pdf")
    fiche_ecu_simulator(out_dir / "Fiche_ecu_simulator.pdf")
    fiche_test_ecu_simulator(out_dir / "Fiche_test_ecu_simulator.pdf")
    fiche_diag_tester(out_dir / "Fiche_diag_tester.pdf")
    fiche_test_diag_tester(out_dir / "Fiche_test_diag_tester.pdf")
    fiche_test_requirements(out_dir / "Fiche_test_requirements.pdf")
    fiche_rapport_validation(out_dir / "Fiche_rapport_validation.pdf")
    fiche_integration_continue(out_dir / "Fiche_integration_continue.pdf")
    print("Fiches générées dans", out_dir)
