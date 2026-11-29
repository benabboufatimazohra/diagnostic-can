import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, KeepTogether)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Cal", F + "calibri.ttf"))
pdfmetrics.registerFont(TTFont("CalB", F + "calibrib.ttf"))
pdfmetrics.registerFont(TTFont("CalI", F + "calibrii.ttf"))
pdfmetrics.registerFont(TTFont("Mono", F + "consola.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Cal", normal="Cal", bold="CalB", italic="CalI", boldItalic="CalB")

NAVY = colors.HexColor("#1F3A5F")
TEAL = colors.HexColor("#1B7F86")
LIGHT = colors.HexColor("#EEF3F8")
GRID = colors.HexColor("#C5D1DE")
ORANGE = colors.HexColor("#C8641E")

base = ParagraphStyle("b", fontName="Cal", fontSize=9.2, leading=11.6, textColor=colors.HexColor("#222222"))
small = ParagraphStyle("s", parent=base, fontSize=8.4, leading=10.2)
title = ParagraphStyle("t", parent=base, fontName="CalB", fontSize=17, leading=20, textColor=NAVY)
sub = ParagraphStyle("st", parent=base, fontName="CalI", fontSize=10, leading=13, textColor=TEAL)
h = ParagraphStyle("h", parent=base, fontName="CalB", fontSize=11.5, leading=14, textColor=NAVY,
                   spaceBefore=7, spaceAfter=3)
cell = ParagraphStyle("c", parent=base, fontSize=8.3, leading=9.9)
cellb = ParagraphStyle("cb", parent=cell, fontName="CalB")
head = ParagraphStyle("hd", parent=cell, fontName="CalB", textColor=colors.white)

def P(t, s=base): return Paragraph(t, s)
def mono(t): return f'<font name="Mono" size="7.8">{t}</font>'

def table(rows, widths, header=True, zebra=True):
    data = []
    for i, r in enumerate(rows):
        st = head if (header and i == 0) else cell
        data.append([c if not isinstance(c, str) else P(c, st) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [("GRID", (0, 0), (-1, -1), 0.4, GRID),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if i % 2 == 0:
                cmds.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(cmds))
    return t

# ---------- architecture diagram ----------
def arrow(d, x1, y, x2, color):
    d.add(Line(x1, y, x2, y, strokeColor=color, strokeWidth=1.2))
    s = 4 if x2 > x1 else -4
    d.add(Polygon([x2, y, x2 - s, y + 3, x2 - s, y - 3], fillColor=color, strokeColor=color))

def box(d, x, y, w, hgt, t1, t2, fill):
    d.add(Rect(x, y, w, hgt, rx=5, ry=5, fillColor=fill, strokeColor=None))
    d.add(String(x + w / 2, y + hgt - 15, t1, fontName="CalB", fontSize=9.5,
                 fillColor=colors.white, textAnchor="middle"))
    d.add(String(x + w / 2, y + hgt - 27, t2, fontName="Mono", fontSize=7.2,
                 fillColor=colors.white, textAnchor="middle"))

W = 17.6 * cm
d = Drawing(W, 104)
bw, bh = 108, 40
x1, x2, x3 = 0, (W - bw) / 2, W - bw
yb = 52
box(d, x1, yb, bw, bh, "Outil de diagnostic", "diag_tester.py", TEAL)
box(d, x2, yb, bw, bh, "Bus CAN virtuel", "python-can (virtual)", colors.HexColor("#5B6B7C"))
box(d, x3, yb, bw, bh, "ECU moteur simulé", "ecu_simulator.py", NAVY)
# request / response arrows
arrow(d, x1 + bw + 2, yb + 28, x2 - 2, TEAL)
arrow(d, x2 + bw + 2, yb + 28, x3 - 2, TEAL)
arrow(d, x3 - 2, yb + 10, x2 + bw + 2, NAVY)
arrow(d, x2 - 2, yb + 10, x1 + bw + 2, NAVY)
d.add(String((x1 + bw + x2) / 2, yb + 32, "requête  (ID 0x7DF)", fontName="Cal", fontSize=7.3,
             fillColor=TEAL, textAnchor="middle"))
d.add(String((x2 + bw + x3) / 2, yb + 32, "02 01 0D", fontName="Mono", fontSize=7,
             fillColor=TEAL, textAnchor="middle"))
d.add(String((x2 + bw + x3) / 2, yb + 1, "03 41 0D 32", fontName="Mono", fontSize=7,
             fillColor=NAVY, textAnchor="middle"))
d.add(String((x1 + bw + x2) / 2, yb + 1, "réponse  (ID 0x7E8)", fontName="Cal", fontSize=7.3,
             fillColor=NAVY, textAnchor="middle"))
# test bench
d.add(Rect(0, 4, W, 30, rx=5, ry=5, fillColor=colors.HexColor("#FBEFE6"),
           strokeColor=ORANGE, strokeWidth=0.8, strokeDashArray=[3, 2]))
d.add(String(W / 2, 21, "Banc de tests automatisés  (pytest  —  tests/test_requirements.py)",
             fontName="CalB", fontSize=9, fillColor=ORANGE, textAnchor="middle"))
d.add(String(W / 2, 10, "joue le rôle du testeur, envoie les requêtes, vérifie chaque exigence REQ-xx et génère un rapport",
             fontName="Cal", fontSize=7.6, fillColor=colors.HexColor("#6B4A2E"), textAnchor="middle"))

story = []
story += [P("Simulateur de diagnostic OBD-II sur bus CAN", title),
          P("avec banc de validation automatisée — fiche projet : concept, vocabulaire, normes ISO, cahier des charges", sub),
          Spacer(1, 4)]

# 1. Concept
story.append(P("1. Le concept en 30 secondes", h))
story.append(P(
    "Dans une voiture, des dizaines de calculateurs (<b>ECU</b>) échangent des messages sur le <b>bus CAN</b>. "
    "Quand un garagiste branche sa « valise » sur la prise <b>OBD-II</b>, l'outil envoie une <b>requête</b> sur le bus "
    "et le calculateur moteur <b>répond</b> avec une valeur (vitesse, régime, température) ou avec ses <b>codes défauts (DTC)</b>. "
    "Le projet reproduit ce dialogue en <b>deux phases</b>. <b>Phase 1 (SIL) :</b> un ECU moteur virtuel et un outil de diagnostic "
    "communiquent en Python sur un bus CAN simulé (schéma ci-dessous). <b>Phase 2 (HIL) :</b> l'ECU tourne sur un vrai "
    "microcontrôleur ESP32, relié par un vrai bus CAN à un second ESP32 qui sert d'outil de diagnostic. Dans les deux phases, le même "
    "<b>banc de tests automatisés</b> vérifie que l'ECU respecte son cahier des charges, comme le fait un ingénieur validation "
    "chez un constructeur ou un équipementier."))
story.append(Spacer(1, 5))
story.append(d)

# 2. Comprendre une trame
story.append(P("2. Lire une trame de diagnostic (exemple réel)", h))
story.append(table([
    ["Octet", "Requête « vitesse ? »  (ID 0x7DF)", "Réponse ECU  (ID 0x7E8)"],
    ["0", "<b>02</b> : 2 octets utiles suivent (en-tête ISO-TP)", "<b>03</b> : 3 octets utiles suivent"],
    ["1", "<b>01</b> : service 01 = « données en temps réel »", "<b>41</b> : réponse positive = service + 0x40"],
    ["2", "<b>0D</b> : PID 0x0D = vitesse véhicule", "<b>0D</b> : rappel du PID demandé"],
    ["3", "—", "<b>32</b> : valeur = 0x32 = <b>50 km/h</b>"],
], [1.3 * cm, 8.15 * cm, 8.15 * cm]))
story.append(Spacer(1, 3))
story.append(P("Autres formules : régime moteur PID 0x0C = ((A×256)+B)/4 tr/min · température liquide PID 0x05 = A − 40 °C · "
               "lecture des défauts = service 03 (réponse 0x43) · effacement = service 04 (réponse 0x44).", small))

# 3. Glossaire
story.append(P("3. Vocabulaire à maîtriser (et à placer en entretien)", h))
g = [
    ["ECU", "Electronic Control Unit : un calculateur (moteur, ABS, airbag…)."],
    ["Bus CAN", "Réseau série multi-maîtres. Chaque trame a un <b>ID</b> (11 bits), un <b>DLC</b> (longueur 0–8) et des <b>données</b>. L'ID le plus petit gagne l'<b>arbitrage</b> (priorité)."],
    ["OBD-II", "On-Board Diagnostics : diagnostic légal, obligatoire, lié aux émissions polluantes. Prise standard à 16 broches."],
    ["Service / PID", "Service = type de demande (01 lire, 03 défauts, 04 effacer). PID = identifiant de la donnée demandée."],
    ["DTC", "Diagnostic Trouble Code : un code défaut, par ex. <b>P0217</b> = surchauffe moteur (P = groupe motopropulseur)."],
    ["MIL", "Malfunction Indicator Lamp : le voyant moteur orange sur le tableau de bord."],
    ["ISO-TP", "Couche transport qui découpe les messages de plus de 8 octets en plusieurs trames CAN (ISO 15765-2)."],
    ["UDS", "Unified Diagnostic Services : le diagnostic « constructeur », plus riche que l'OBD (ISO 14229)."],
    ["Exigence", "Phrase testable du cahier des charges, avec un identifiant unique (REQ-01…)."],
    ["Traçabilité", "Lien exigence ↔ test ↔ résultat. Chaque exigence doit être couverte par au moins un test."],
    ["SIL / HIL", "Software / Hardware-in-the-Loop : tester le logiciel dans un environnement simulé (SIL, phase 1) ou sur un vrai calculateur branché à un banc de test (HIL, phase 2 avec les ESP32)."],
    ["Transceiver", "Composant qui convertit les signaux logiques du microcontrôleur en signaux différentiels CAN-H / CAN-L (ici le SN65HVD230, ISO 11898-2)."],
    ["Terminaison", "Résistance de 120 Ω à chaque extrémité du bus pour éviter les réflexions du signal (≈ 60 Ω mesurés entre CAN-H et CAN-L)."],
    ["Cycle en V", "Méthode de développement automobile : spécifier à gauche, coder en bas, tester et valider à droite."],
    ["Non-régression", "Relancer tous les tests après chaque modification pour vérifier que rien ne s'est cassé."],
]
story.append(table([[P(a, cellb), b] for a, b in g], [2.7 * cm, 14.9 * cm], header=False))

# 4. Normes
story.append(P("4. Les normes que l'on retrouve dans les offres d'emploi", h))
n = [
    ["Norme", "Sujet", "Lien avec ce projet"],
    ["<b>ISO 11898</b>", "Le bus CAN lui-même : trames, arbitrage, couche physique.", "Format des trames échangées."],
    ["<b>ISO 15765</b>", "Diagnostic sur CAN (DoCAN). Partie 2 = ISO-TP, partie 4 = OBD sur CAN.", "IDs 0x7DF/0x7E8, octet d'en-tête, padding."],
    ["<b>SAE J1979</b> / ISO 15031", "Services et PIDs OBD-II, format des codes défauts (DTC).", "Services 01, 03, 04 et calcul des valeurs."],
    ["<b>ISO 14229</b> (UDS)", "Diagnostic constructeur : services 0x22, 0x19, 0x14, codes de réponse négative.", "Évolution possible du projet."],
    ["<b>ISO 26262</b>", "Sécurité fonctionnelle : niveaux ASIL, exigences, vérification, traçabilité.", "Démarche exigences → tests → preuves."],
    ["<b>ASPICE</b>", "Automotive SPICE : qualité des processus logiciels (basé sur ISO/IEC 33000). SWE.4 à SWE.6 = tests.", "Matrice de traçabilité, rapport de test."],
    ["<b>ISO/SAE 21434</b>", "Cybersécurité des véhicules.", "Ouverture : détection de trames suspectes."],
]
story.append(table(n, [3.4 * cm, 8.1 * cm, 6.1 * cm]))
story.append(Spacer(1, 3))
story.append(P("<b>Honnêteté sur le CV :</b> ce projet ne rend pas un logiciel « certifié ISO 26262 ». Écris plutôt "
               "« <i>notions de</i> ISO 11898, ISO 15765, ISO 14229 » et « <i>démarche inspirée de</i> ISO 26262 / ASPICE ». "
               "Les recruteurs apprécient cette précision, et tu pourras expliquer chaque norme en entretien.", small))

# 5. Cahier des charges
story.append(P("5. Cahier des charges", h))
story.append(P("<b>Objectif :</b> développer un ECU moteur simulé qui répond au diagnostic OBD-II sur CAN, et prouver par des tests "
               "automatisés qu'il respecte ses exigences, d'abord en simulation puis sur matériel réel. "
               "<b>Contraintes :</b> phase 1 en Python 3 avec python-can (bus virtuel) et pytest sous Windows ; phase 2 sur ESP32 "
               "(contrôleur CAN intégré TWAI, 500 kbit/s) ; mêmes exigences et mêmes tests pour les deux phases ; code versionné "
               "avec Git (une branche par fonctionnalité) et publié sur GitHub et GitLab."))
story.append(Spacer(1, 4))
req = [
    ["ID", "Exigence fonctionnelle", "Critère de validation (test pytest)"],
    ["REQ-01", "L'ECU répond au service 01, PID 0x0D (vitesse).", "Réponse 41 0D sur l'ID 0x7E8 en moins de 100 ms, valeur correcte."],
    ["REQ-02", "L'ECU répond au PID 0x0C (régime moteur).", "Valeur décodée = ((A×256)+B)/4, égale au régime simulé."],
    ["REQ-03", "L'ECU répond au PID 0x05 (température du liquide).", "Valeur décodée = A − 40 °C, égale à la température simulée."],
    ["REQ-04", "Si la température dépasse 110 °C, l'ECU enregistre le DTC P0217 et allume le MIL.", "Simuler 115 °C, puis vérifier que le DTC est stocké et que le MIL est allumé."],
    ["REQ-05", "Le service 03 renvoie la liste des DTC stockés.", "Réponse 43 01 02 17 quand seul P0217 est présent."],
    ["REQ-06", "Le service 04 efface les DTC et éteint le MIL.", "Réponse 44, puis le service 03 ne renvoie aucun DTC."],
    ["REQ-07", "Un PID non supporté est ignoré, conformément à SAE J1979.", "Aucune réponse dans un délai de 200 ms."],
]
story.append(table(req, [1.5 * cm, 8.0 * cm, 8.1 * cm]))
story.append(Spacer(1, 4))
nf = [
    ["Exigences non fonctionnelles", "Livrables"],
    ["• Tests 100 % automatisés, relancés à chaque modification (non-régression)<br/>"
     "• Rapport de test généré automatiquement (HTML ou JUnit XML)<br/>"
     "• Chaque exigence REQ-xx est couverte par au moins un test<br/>"
     "• Historique Git propre : commits courts et messages clairs",
     "• " + mono("ecu_simulator.py") + ", " + mono("diag_tester.py") + ", " + mono("obd_protocol.py") + "<br/>"
     "• " + mono("tests/test_requirements.py") + " avec le rapport de test<br/>"
     "• " + mono("docs/traceability.md") + " : la matrice exigence ↔ test ↔ résultat<br/>"
     "• " + mono("README.md") + " : concept, schéma, lancement, normes utilisées"],
]
story.append(table(nf, [8.8 * cm, 8.8 * cm], zebra=False))

# 6. Materiel
story.append(P("6. Matériel de la phase 2 (HIL)", h))
hw = [
    ["Composant", "Rôle dans le véhicule simulé"],
    ["ESP32 n°1 + transceiver SN65HVD230", "<b>ECU moteur</b> : lit les capteurs, stocke les DTC, répond aux requêtes OBD-II sur le bus CAN."],
    ["ESP32 n°2 + transceiver SN65HVD230", "<b>Outil de diagnostic</b>, relié au PC en USB : relaie les requêtes du banc de test vers le bus CAN."],
    ["2 résistances de 120 Ω", "<b>Terminaisons</b> aux deux extrémités du bus (souvent déjà soudées sur les modules, marquées « 121 »)."],
    ["Potentiomètre 10 kΩ (+ DHT11)", "<b>Capteur de température moteur</b> : le potentiomètre simule 0 à 130 °C pour provoquer la surchauffe (REQ-04) ; le DHT11 donne une mesure réelle."],
    ["LED + résistance 220 Ω · buzzer", "<b>Voyant moteur (MIL)</b> et alerte sonore de surchauffe."],
    ["Breadboard, fils, 2 câbles USB", "Câblage du bus (CAN-H avec CAN-H, CAN-L avec CAN-L, masses communes) et alimentation."],
]
story.append(table(hw, [5.4 * cm, 12.2 * cm]))

# 7. CV
story.append(P("7. Ce que tu pourras écrire sur ton CV", h))
cv = Table([[P(
    "<b>Simulateur de diagnostic OBD-II sur bus CAN avec validation automatisée</b> (Python, ESP32, pytest, Git) — <i>en cours</i><br/>"
    "• Développement d'un ECU moteur répondant aux services OBD-II (SAE J1979 / ISO 15765-4) sur bus CAN (ISO 11898), "
    "d'abord simulé en Python puis embarqué sur ESP32 avec transceiver SN65HVD230.<br/>"
    "• Gestion des codes défauts (DTC) et du voyant MIL : détection de surchauffe, lecture et effacement.<br/>"
    "• Banc de tests automatisés en SIL puis en HIL : 7 exigences tracées, matrice de traçabilité et rapport de test, "
    "selon une démarche inspirée du cycle en V, d'ISO 26262 et d'ASPICE.", cell)]], colWidths=[17.6 * cm])
cv.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEBEFORE", (0, 0), (0, -1), 3, TEAL),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
story.append(cv)

def footer(c, doc):
    c.saveState()
    c.setFont("Cal", 7.5)
    c.setFillColor(colors.HexColor("#888888"))
    c.drawRightString(A4[0] - 1.7 * cm, 1.0 * cm, f"Fiche projet — Diagnostic CAN  ·  page {doc.page}")
    c.restoreState()

out = sys.argv[1]
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=1.7 * cm, rightMargin=1.7 * cm,
                        topMargin=1.4 * cm, bottomMargin=1.5 * cm,
                        title="Simulateur de diagnostic OBD-II sur bus CAN", author="Fiche projet")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
