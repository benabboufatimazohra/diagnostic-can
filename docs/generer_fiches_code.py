"""
Génère les fiches PDF qui expliquent chaque fichier de code (docs/fiches/).

Lancer :  python docs/generer_fiches_code.py
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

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
pip install -r requirements.txt       # 3. installe python-can, pytest et reportlab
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


if __name__ == "__main__":
    out_dir = Path(__file__).parent / "fiches"
    out_dir.mkdir(exist_ok=True)
    fiche_obd_protocol(out_dir / "Fiche_obd_protocol.pdf")
    fiche_test_obd_protocol(out_dir / "Fiche_test_obd_protocol.pdf")
    print("Fiches générées dans", out_dir)
