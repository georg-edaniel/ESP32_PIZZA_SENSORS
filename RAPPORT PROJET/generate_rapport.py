"""
Génère le rapport de projet Pizza Line en format Word professionnel.
Style calqué sur AIIA1015_Projet_Machine_de_remplissage...pdf
"""

from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ─────────────────────────────────────────────────────────────────────────────
# MARGES
# ─────────────────────────────────────────────────────────────────────────────
for section in doc.sections:
    section.top_margin    = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin   = Cm(3.0)
    section.right_margin  = Cm(2.5)

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
BLUE_DARK  = RGBColor(0x00, 0x33, 0x66)   # bleu marine titre
BLUE_MED   = RGBColor(0x1F, 0x49, 0x7D)   # bleu section
BLUE_LIGHT = RGBColor(0xBD, 0xD7, 0xEE)   # fond en-tête tableau
GREY_LIGHT = RGBColor(0xF2, 0xF2, 0xF2)   # fond ligne paire
RED_ALARM  = RGBColor(0xC0, 0x00, 0x00)
GREEN_OK   = RGBColor(0x37, 0x86, 0x10)

def set_cell_bg(cell, hex_color):
    """Colore le fond d'une cellule."""
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement('w:shd')
    shd.set(qn('w:val'),   'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'),  hex_color)
    tcPr.append(shd)

def set_cell_border(cell, **kwargs):
    """Ajoute des bordures fines à une cellule."""
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        tag = OxmlElement('w:{}'.format(edge))
        tag.set(qn('w:val'),   kwargs.get('val',   'single'))
        tag.set(qn('w:sz'),    kwargs.get('sz',    '4'))
        tag.set(qn('w:space'), '0')
        tag.set(qn('w:color'), kwargs.get('color', '1F497D'))
        tcBorders.append(tag)
    tcPr.append(tcBorders)

def heading1(text, numbered=True, num=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after  = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text.upper())
    run.font.size  = Pt(13)
    run.font.bold  = True
    run.font.color.rgb = BLUE_DARK
    # ligne sous le titre
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bot  = OxmlElement('w:bottom')
    bot.set(qn('w:val'),   'single')
    bot.set(qn('w:sz'),    '6')
    bot.set(qn('w:space'), '1')
    bot.set(qn('w:color'), '003366')
    pBdr.append(bot)
    pPr.append(pBdr)
    return p

def heading2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.size  = Pt(11)
    run.font.bold  = True
    run.font.color.rgb = BLUE_MED
    return p

def heading3(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(text)
    run.font.size      = Pt(10.5)
    run.font.bold      = True
    run.font.italic    = True
    run.font.color.rgb = BLUE_MED
    return p

def body(text, indent=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    if indent:
        p.paragraph_format.left_indent = Cm(0.5)
    run = p.add_run(text)
    run.font.size = Pt(10)
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent   = Cm(0.5 + level * 0.5)
    p.paragraph_format.space_after   = Pt(2)
    run = p.add_run(text)
    run.font.size = Pt(10)
    return p

def add_table(headers, rows, col_widths=None, zebra=True):
    """Crée un tableau formaté avec en-tête bleu."""
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = 'Table Grid'

    # En-tête
    hdr_cells = t.rows[0].cells
    for i, h in enumerate(headers):
        cell = hdr_cells[i]
        set_cell_bg(cell, '003366')
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.font.bold       = True
        run.font.size       = Pt(9.5)
        run.font.color.rgb  = RGBColor(0xFF, 0xFF, 0xFF)

    # Données
    for r_idx, row_data in enumerate(rows):
        cells = t.rows[r_idx + 1].cells
        bg = 'F2F2F2' if (zebra and r_idx % 2 == 1) else 'FFFFFF'
        for c_idx, val in enumerate(row_data):
            cell = cells[c_idx]
            set_cell_bg(cell, bg)
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.size = Pt(9)

    # Largeurs colonnes
    if col_widths:
        for row in t.rows:
            for i, cell in enumerate(row.cells):
                cell.width = Cm(col_widths[i])

    doc.add_paragraph()
    return t

def page_break():
    doc.add_page_break()

def add_header_footer():
    """Ajoute en-tête et pied de page sur toutes les sections."""
    for section in doc.sections:
        # EN-TÊTE
        header = section.header
        header.is_linked_to_previous = False
        for p in header.paragraphs:
            p.clear()
        hp = header.paragraphs[0]
        hp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = hp.add_run("AIIA1015 - Projet final - programme Internet des projets")
        run.font.size      = Pt(9)
        run.font.italic    = True
        run.font.color.rgb = RGBColor(0x60, 0x60, 0x60)
        # ligne sous l'en-tête
        pPr = hp._p.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bot  = OxmlElement('w:bottom')
        bot.set(qn('w:val'),   'single')
        bot.set(qn('w:sz'),    '4')
        bot.set(qn('w:space'), '1')
        bot.set(qn('w:color'), 'AAAAAA')
        pBdr.append(bot)
        pPr.append(pBdr)

        # PIED DE PAGE
        footer = section.footer
        footer.is_linked_to_previous = False
        for p in footer.paragraphs:
            p.clear()
        fp = footer.paragraphs[0]
        fp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = fp.add_run("Ligne de production automatique de pizzas   |   Konan Dominique Kouassi   |   ")
        run.font.size      = Pt(8)
        run.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
        # Numéro de page
        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')
        instrText = OxmlElement('w:instrText')
        instrText.text = 'PAGE'
        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'end')
        run2 = fp.add_run()
        run2.font.size = Pt(8)
        run2.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
        run2._r.append(fldChar1)
        run2._r.append(instrText)
        run2._r.append(fldChar2)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE DE COUVERTURE
# ─────────────────────────────────────────────────────────────────────────────

# Bandeau titre haut
p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after  = Pt(4)
run = p.add_run("AIIA1015 - Projet final - programme Internet des projets")
run.font.size      = Pt(11)
run.font.bold      = True
run.font.color.rgb = BLUE_DARK
# Ligne séparatrice
pPr = p._p.get_or_add_pPr()
pBdr = OxmlElement('w:pBdr')
bot  = OxmlElement('w:bottom')
bot.set(qn('w:val'),   'thick')
bot.set(qn('w:sz'),    '8')
bot.set(qn('w:space'), '1')
bot.set(qn('w:color'), '003366')
pBdr.append(bot)
pPr.append(pBdr)

# Espacement avant le titre principal
for _ in range(8):
    doc.add_paragraph()

# Titre principal
p = doc.add_paragraph()
p.paragraph_format.alignment    = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after  = Pt(6)
run = p.add_run("Ligne de production automatique de pizzas")
run.font.size      = Pt(22)
run.font.bold      = True
run.font.color.rgb = BLUE_DARK

# Sous-titre
p = doc.add_paragraph()
p.paragraph_format.alignment   = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(4)
run = p.add_run("Supervision IIoT et intégration ERP")
run.font.size      = Pt(14)
run.font.italic    = True
run.font.color.rgb = BLUE_MED

# Ligne décorative
p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("─" * 45)
run.font.color.rgb = BLUE_MED
run.font.size      = Pt(12)

for _ in range(10):
    doc.add_paragraph()

# Infos auteur/date
p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Présenté par :\n")
run.font.size = Pt(11)
run = p.add_run("KONAN DOMINIQUE KOUASSI")
run.font.size = Pt(12)
run.font.bold = True
run.font.color.rgb = BLUE_DARK

p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Date :\n")
run.font.size = Pt(11)
run = p.add_run("Avril 2026")
run.font.size = Pt(12)
run.font.bold = True

p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Client :\n")
run.font.size = Pt(10)
run = p.add_run("CCNB — Représentant : M. Christophe Honvo")
run.font.size = Pt(11)
run.font.italic = True

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# TABLE DES MATIÈRES (manuelle)
# ─────────────────────────────────────────────────────────────────────────────
p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(16)
run = p.add_run("Table des matières")
run.font.size      = Pt(16)
run.font.bold      = True
run.font.color.rgb = BLUE_DARK

toc_entries = [
    ("I.",    "Introduction",                                              "iii"),
    ("1.",    "Définition du projet",                                      "1"),
    ("2.",    "Architecture globale du système",                           "3"),
    ("3.",    "Intégration ERP — Odoo 19",                                 "5"),
    ("4.",    "Liste des composants",                                      "7"),
    ("5.",    "Architecture logicielle Ignition",                          "9"),
    ("5.1",   "Vues Perspective",                                          "9"),
    ("5.2",   "Timer de simulation et logique de production",              "10"),
    ("5.3",   "Recettes de production",                                    "11"),
    ("6.",    "Intégration PLC ClickPLUS C2-03CPU-2",                      "12"),
    ("6.1",   "Mapping I/O — Actionneurs",                                 "12"),
    ("6.2",   "Capteurs ESP32 — RS-485 Modbus RTU",                        "13"),
    ("7.",    "Alarmes et indicateurs de performance (OEE)",               "15"),
    ("8.",    "Historique de production",                                   "16"),
    ("9.",    "Défis rencontrés",                                           "17"),
    ("10.",   "Références",                                                 "18"),
]

toc_table = doc.add_table(rows=len(toc_entries), cols=3)
toc_table.alignment = WD_TABLE_ALIGNMENT.CENTER
# Supprimer les bordures du tableau TOC
for row in toc_table.rows:
    for cell in row.cells:
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        tcBorders = OxmlElement('w:tcBorders')
        for edge in ('top','left','bottom','right'):
            tag = OxmlElement('w:{}'.format(edge))
            tag.set(qn('w:val'),   'none')
            tag.set(qn('w:sz'),    '0')
            tag.set(qn('w:space'), '0')
            tag.set(qn('w:color'), 'auto')
            tcBorders.append(tag)
        tcPr.append(tcBorders)

for i, (num, title, pg) in enumerate(toc_entries):
    cells = toc_table.rows[i].cells
    cells[0].width = Cm(1.5)
    cells[1].width = Cm(12.5)
    cells[2].width = Cm(1.5)
    is_main = not num[0].isdigit() or (len(num) == 2 and num[1] == '.')
    size = Pt(10.5) if is_main else Pt(10)
    bold = True if (not num[0].isdigit() or num.endswith('.') and len(num) == 2) else False

    for c_idx, val in enumerate([num, title, pg]):
        p = cells[c_idx].paragraphs[0]
        p.paragraph_format.space_after = Pt(3)
        if c_idx == 2:
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run(val)
        run.font.size = size
        run.font.bold = is_main
        if is_main:
            run.font.color.rgb = BLUE_DARK

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# INTRODUCTION
# ─────────────────────────────────────────────────────────────────────────────
p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("I.    INTRODUCTION")
run.font.size      = Pt(13)
run.font.bold      = True
run.font.color.rgb = BLUE_DARK

doc.add_paragraph()
body(
    "Ce projet de fin d'études, réalisé dans le cadre du programme AIIA1015 — Internet des projets du CCNB, "
    "vise à concevoir et mettre en œuvre un prototype fonctionnel d'une ligne de production automatique de pizzas. "
    "Le système intègre l'ensemble de la chaîne industrielle moderne : de la prise de commande client dans un ERP "
    "(Odoo 19) jusqu'au contrôle physique des actionneurs sur le terrain via un automate programmable industriel "
    "(PLC ClickPLUS), en passant par une supervision SCADA complète développée avec Ignition Perspective."
)
body(
    "Le prototype simule une ligne d'assemblage de pizzas composée d'un convoyeur et de quatre stations "
    "de distribution (sauce, fromage, viande, condiments). Des capteurs intelligents à base de microcontrôleurs "
    "ESP32 assurent la surveillance en temps réel des températures de sauce et des niveaux des cuves d'ingrédients, "
    "communiquant avec le PLC via le protocole Modbus RTU RS-485."
)
body(
    "L'originalité de ce projet réside dans son architecture IIoT complète : une commande passée dans Odoo "
    "déclenche automatiquement le cycle de production via un bus de messages MQTT, sans intervention manuelle. "
    "Ce projet constitue ainsi une démonstration concrète de l'intégration ERP–SCADA–PLC–Capteurs, "
    "reflétant les pratiques de l'industrie 4.0."
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1 — DÉFINITION DU PROJET
# ─────────────────────────────────────────────────────────────────────────────
heading1("1. DÉFINITION DU PROJET")

add_table(
    headers=["", ""],
    rows=[
        ["Description du projet",
         "But et objectif du projet\n"
         "Créer un prototype d'une ligne de production automatique de pizzas pilotée par un PLC IIoT "
         "connecté à un ERP Odoo 19. Le système intègre des capteurs intelligents ESP32, une supervision "
         "SCADA Ignition Perspective et un bus de communication MQTT pour relier l'ERP à la production."],
        ["Portée du projet",
         "Le prototype doit :\n"
         "• Recevoir les commandes depuis Odoo 19 via MQTT\n"
         "• Commander un convoyeur et 4 stations de distribution via PLC\n"
         "• Surveiller en temps réel température et niveaux (3× ESP32 / DS18B20 / HC-SR04)\n"
         "• Offrir une interface HMI complète (5 vues Perspective)\n"
         "• Gérer des recettes, des alarmes, l'historique et l'OEE"],
        ["Durée du projet", "4 mois (janvier 2026 — avril 2026)"],
    ],
    col_widths=[4.5, 12.0],
    zebra=False,
)

heading2("Information du projet")
add_table(
    headers=["Élément", "Information"],
    rows=[
        ["Titre du projet",      "Ligne de production automatique de pizzas avec supervision IIoT"],
        ["Client",               "CCNB"],
        ["Représentant client",  "Monsieur Christophe Honvo"],
        ["Gestionnaire projet",  "Dominique KOUASSI"],
        ["Membres de l'équipe",  "Dominique KOUASSI — Consultant IIoT"],
        ["Date de début",        "15 janvier 2026"],
        ["Date de remise",       "Avril 2026"],
    ],
    col_widths=[5.0, 11.5],
)

heading2("Besoin en ressources")
heading3("Ressources humaines")
bullet("Technicien en IdO / Consultant IIoT")

heading3("Ressources matérielles et logiciels")
bullet("Ordinateur portable (PC Gateway Ignition + Odoo)")
bullet("PLC ClickPLUS C2-03CPU-2 et cartes d'extension")
bullet("3× ESP32 + capteurs DS18B20 et HC-SR04")
bullet("Ignition by Inductive Automation (SCADA)")
bullet("Odoo 19 (ERP, déployé via Docker)")
bullet("CLICK Programming Software (Ladder PLC)")
bullet("Arduino IDE (firmware ESP32)")

heading2("Analyse des risques")
add_table(
    headers=["Risque", "Niveau", "Mesure corrective"],
    rows=[
        ["Indisponibilité du PLC",         "Élevé",  "Mode simulation pure (PLC_ENABLED = False dans le timer Ignition)"],
        ["Défaillance capteur ESP32",       "Moyen",  "Valeur sentinelle −99.9°C / −1% détectée → alarme générée, fallback simulation"],
        ["Perte connexion MQTT",            "Moyen",  "Notification automatique dans le chatter de la commande Odoo"],
        ["Désynchronisation ERP–Production","Faible", "Fichier pending.json avec gestion de statut (pending / processing / done)"],
        ["Dépassement température sauce",   "Élevé",  "Alarme HMI + LED rouge clignotante sur ESP32 (≥ 85°C)"],
    ],
    col_widths=[4.5, 2.0, 10.0],
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2 — ARCHITECTURE GLOBALE
# ─────────────────────────────────────────────────────────────────────────────
heading1("2. ARCHITECTURE GLOBALE DU SYSTÈME")

body(
    "Le système est organisé en quatre couches communicantes qui forment une chaîne IIoT complète, "
    "depuis la prise de commande client jusqu'aux actionneurs physiques sur la ligne de production."
)

# Schéma en tableau ASCII stylisé
p = doc.add_paragraph()
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after  = Pt(6)
run = p.add_run(
    "COUCHE ERP\n"
    "Odoo 19  —  port 8069\n"
    "Sale Order  →  module pizza_line_connector  →  MQTT publish\n"
    "↓  MQTT (Mosquitto broker — port 1883)\n"
    "COUCHE SUPERVISION\n"
    "Ignition Gateway  —  port 8088\n"
    "Timer 500 ms  →  Tags OPC-UA  →  5 Vues Perspective\n"
    "↓  Modbus TCP (port 502)\n"
    "COUCHE CONTRÔLE\n"
    "PLC ClickPLUS C2-03CPU-2\n"
    "Y1 Convoyeur  |  Y3 Pompe sauce  |  Y4 Fromage  |  Y5 Viande  |  Y6 Condiments\n"
    "↓  RS-485 Modbus RTU\n"
    "COUCHE CAPTEURS\n"
    "3× ESP32 indépendants\n"
    "DS18B20 (température)  +  HC-SR04 (niveau cuve)  +  LEDs statut\n"
    "Slave 1 = Tomate   |   Slave 2 = Donair   |   Slave 3 = BBQ"
)
run.font.name = 'Courier New'
run.font.size = Pt(9)
run.font.color.rgb = BLUE_DARK

doc.add_paragraph()
body(
    "Le flux de données est bidirectionnel : les capteurs remontent les valeurs vers Ignition via le PLC "
    "(Modbus RTU → TCP), tandis que les commandes descendent depuis Odoo vers le terrain via MQTT puis "
    "les tags Ignition vers le PLC (Modbus TCP)."
)

heading2("Adressage réseau")
add_table(
    headers=["Équipement", "Adresse IP", "Port / Protocole"],
    rows=[
        ["PC Gateway (Ignition + Odoo)",  "192.168.2.191 / 192.168.10.126", "8088 (HTTP), 8069 (Odoo)"],
        ["PLC ClickPLUS C2-03CPU-2",      "192.168.10.200",                 "502 (Modbus TCP)"],
        ["Mosquitto MQTT Broker",         "localhost (host.docker.internal)","1883 (MQTT)"],
        ["Odoo (Docker container)",       "localhost",                       "8069 (HTTP/JSON-RPC)"],
        ["ESP32 × 3 (terrain)",           "RS-485 bus",                     "9600 baud Modbus RTU"],
    ],
    col_widths=[5.5, 6.0, 5.0],
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3 — ODOO
# ─────────────────────────────────────────────────────────────────────────────
heading1("3. INTÉGRATION ERP — ODOO 19")

body(
    "Odoo 19 joue le rôle d'ERP (Enterprise Resource Planning) dans ce projet. Il gère la relation client, "
    "les produits et les commandes de vente. Un module custom développé spécifiquement pour ce projet, "
    "pizza_line_connector, assure le pont entre le monde ERP et la ligne de production IIoT."
)

heading2("3.1  Déploiement")
body("Odoo 19 est déployé via Docker Compose avec deux conteneurs :")
add_table(
    headers=["Conteneur", "Image", "Port", "Rôle"],
    rows=[
        ["pizza_odoo",     "Build local (Odoo 19)",  "8069",  "Serveur applicatif Odoo"],
        ["pizza_postgres", "postgres:15",             "5432",  "Base de données PostgreSQL"],
    ],
    col_widths=[4.0, 5.0, 2.0, 5.5],
)
body("Les modules custom sont montés dans /mnt/extra-addons via un volume Docker (./addons).")

heading2("3.2  Module pizza_line_connector")
body(
    "Ce module étend deux modèles natifs d'Odoo (product.template et sale.order) "
    "pour ajouter la notion de recette de production pizza et déclencher automatiquement "
    "la fabrication à la confirmation d'une commande."
)

heading3("Extension du modèle Produit (product.template)")
body("Chaque produit peut être marqué « Produit Pizza Line » avec sa recette associée :")
add_table(
    headers=["Champ Odoo", "Type", "Valeurs possibles"],
    rows=[
        ["is_pizza",         "Boolean",   "True / False"],
        ["pizza_sauce",      "Selection", "tomate (ID=1) | donair (ID=2)"],
        ["pizza_fromage",    "Selection", "mozza (1) | cheddar (2) | mixte (3) | vegan (4)"],
        ["pizza_viande",     "Selection", "aucune (0) | donair (1) | boeuf (2) | salami (3)"],
        ["pizza_condiments", "Char",      "ex: oignons,poivrons,champignons"],
    ],
    col_widths=[4.0, 3.0, 9.5],
)
body(
    "Un onglet \"Pizza Line\" est ajouté à la fiche produit dans l'interface Odoo "
    "(visible uniquement si is_pizza est coché)."
)

heading3("Extension du modèle Commande (sale.order)")
body(
    "Lors de la confirmation d'une commande (action_confirm), le module filtre automatiquement "
    "les lignes de commande contenant des produits pizza et publie un message MQTT pour chacune :"
)
add_table(
    headers=["Champ MQTT", "Exemple", "Description"],
    rows=[
        ["order_id",   "S00042",              "Numéro de commande Odoo"],
        ["partner",    "Restaurant Le Napoli","Nom du client"],
        ["product",    "Pizza Classique",     "Nom du produit"],
        ["sauce_id",   "1",                   "ID sauce (1=Tomate, 2=Donair)"],
        ["fromage_id", "1",                   "ID fromage (1=Mozza … 4=Vegan)"],
        ["viande_id",  "0",                   "ID viande (0=Aucune … 3=Salami)"],
        ["condiments", "oignons,poivrons",    "Liste séparée par virgules"],
        ["qty",        "2",                   "Quantité commandée"],
    ],
    col_widths=[3.5, 4.5, 8.5],
)

heading2("3.3  Flux complet Odoo → Production")
steps = [
    "Opérateur crée un Sale Order dans Odoo avec des produits pizza",
    "Confirmation de la commande → action_confirm déclenché",
    "Module filtre les lignes avec is_pizza = True",
    "Publication MQTT sur le topic pizza/commandes (broker Mosquitto :1883)",
    "Subscriber écrit C:/pizza_commands/pending.json avec status='pending'",
    "Timer Ignition (500 ms) détecte le fichier → vérifie si ligne disponible",
    "Si ligne libre → écriture des tags [default]Pizza_Line/Commande/* dans Ignition",
    "Logique de simulation/PLC démarre le convoyeur et les distributeurs",
    "En fin de cycle → done.json créé → pending.json supprimé → compteurs mis à jour",
]
for i, step in enumerate(steps, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Cm(0.5)
    p.paragraph_format.space_after  = Pt(3)
    run = p.add_run(f"{i}.  {step}")
    run.font.size = Pt(10)

doc.add_paragraph()
body(
    "En cas d'échec de la publication MQTT (broker hors ligne), le module génère automatiquement "
    "une notification dans le chatter de la commande Odoo pour alerter l'opérateur."
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4 — LISTE DES COMPOSANTS
# ─────────────────────────────────────────────────────────────────────────────
heading1("4. LISTE DES COMPOSANTS")

add_table(
    headers=["#", "Désignation", "Fournisseur / Source", "Rôle"],
    rows=[
        ["1",  "CLICK PLUS PLC — C2-03CPU-2",          "automationdirect.com",  "Automate principal — Modbus TCP :502"],
        ["2",  "Carte I/O — C2-14D1",                  "automationdirect.com",  "8 entrées X / 6 sorties Y collecteur ouvert"],
        ["3",  "Carte comm. — C2-DCM (RS232/RS485)",   "automationdirect.com",  "Communication série PLC ↔ terrain"],
        ["4",  "ESP32 × 3 (firmware commun)",          "Amazon / Digikey",      "Capteurs sauce : temp + niveau"],
        ["5",  "DS18B20 × 3",                          "Amazon",                "Température sauce (OneWire, GPIO 4)"],
        ["6",  "HC-SR04 × 3",                          "Amazon",                "Niveau cuve ultrasonique (GPIO 12/14)"],
        ["7",  "Module MAX485 × 3",                    "Amazon",                "Conversion RS-485 Modbus RTU (GPIO 16/17/5)"],
        ["8",  "LED Vert/Orange/Rouge × 3 jeux",       "—",                     "Indicateurs visuels niveau + alarme temp"],
        ["9",  "Moteur convoyeur (Y1 — C8193)",        "—",                     "Transport pâte entre les 4 stations"],
        ["10", "Pompe sauce (Y3 — C8195)",             "—",                     "Distribution sauce tomate ou donair"],
        ["11", "Distributeur fromage (Y4 — C8196)",    "—",                     "4 types : Mozza / Cheddar / Mixte / Vegan"],
        ["12", "Distributeur viande (Y5 — C8197)",     "—",                     "3 types : Donair / Bœuf / Salami"],
        ["13", "Distributeur condiments (Y6 — C8198)", "—",                     "5 types : Oignons / Poivrons / Olives / ..."],
        ["14", "Alimentation 24V DC",                  "MEAN WELL (Digikey)",   "PLC et sorties Y"],
        ["15", "Alimentation 5V DC",                   "MEAN WELL (Digikey)",   "ESP32 et circuits logiques"],
        ["16", "PC Gateway / Serveur",                 "—",                     "Ignition Gateway + Odoo Docker"],
        ["17", "Odoo 19 (Docker Compose)",             "odoo.com",              "ERP — gestion commandes clients"],
        ["18", "Mosquitto MQTT Broker",                "Eclipse Foundation",    "Bus de messages Odoo → Ignition"],
        ["19", "Ignition Perspective 8.x",             "inductiveautomation.com","SCADA + HMI 5 vues"],
    ],
    col_widths=[0.8, 5.5, 4.2, 6.0],
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 5 — ARCHITECTURE LOGICIELLE IGNITION
# ─────────────────────────────────────────────────────────────────────────────
heading1("5. ARCHITECTURE LOGICIELLE IGNITION")

heading2("5.1  Vues Perspective")
body(
    "L'interface HMI est développée avec Ignition Perspective et se compose de 5 vues accessibles "
    "via un menu de navigation principal. La résolution est de 1400 × 900 px avec un thème sombre "
    "(dégradé #0A0C0F → #112240)."
)
add_table(
    headers=["Vue", "Composants", "Rôle principal", "URL"],
    rows=[
        ["Menu_Principal",      "45",  "Page d'accueil + navigation entre vues",              "/"],
        ["Pizza_Line_HMI",      "117", "HMI principal : convoyeur, stations, OEE, commandes", "/Pizza_Line_HMI"],
        ["Niveaux_Ingredients", "106", "Cuves sauce / fromage / viande / condiments",          "/Niveaux"],
        ["Vue_Alarmes",         "64",  "Alarmes actives, acquittement, historique",             "/Alarmes"],
        ["Vue_Recettes",        "59",  "Catalogue des 4 recettes avec paramètres",             "/Recettes"],
    ],
    col_widths=[4.5, 2.5, 7.5, 4.0],
)

heading2("5.2  Timer de simulation et logique de production")
body(
    "Un timer Gateway (handleTimerEvent.py) s'exécute toutes les 500 ms et orchestre l'ensemble "
    "de la logique de production. Il assure la gestion du convoyeur, des stations, des compteurs "
    "de production et de l'intégration PLC."
)
add_table(
    headers=["Paramètre", "Valeur", "Description"],
    rows=[
        ["Délai timer",             "500 ms",    "1 tick = 0.5 seconde"],
        ["Vitesse convoyeur",       "1 cm/tick", "2 cm/s en vitesse nominale"],
        ["Longueur convoyeur",      "400 cm",    "4 stations à 80, 160, 240, 320 cm"],
        ["Durée station S1 (sauce)","8 ticks",   "4 secondes de distribution"],
        ["Durée station S2 (fromage)","6 ticks", "3 secondes de distribution"],
        ["Durée station S3 (viande)","8 ticks",  "4 secondes de distribution"],
        ["Durée station S4 (condiments)","6 ticks","3 secondes de distribution"],
        ["Cycle idéal",             "207.0 s",   "Base de calcul OEE Performance"],
        ["Tags gérés",              "82 tags",   "Provider: default, path: pizza_line/..."],
    ],
    col_widths=[5.5, 3.0, 8.0],
)
body(
    "Le timer intègre également la lecture des fichiers JSON de commandes Odoo (MQTT), "
    "la lecture des capteurs PLC (Modbus TCP), la mise à jour des alarmes, "
    "et l'enregistrement de l'historique en base de données SQLite."
)

heading2("5.3  Recettes de production")
body(
    "Cinq recettes sont définies dans le système. Chaque recette spécifie les ingrédients "
    "et les stations actives dans le cycle de production."
)
add_table(
    headers=["ID", "Nom", "Sauce", "Fromage", "Viande", "Condiments", "Stations"],
    rows=[
        ["1", "Pizza Classique",     "Tomate", "Mozza",   "Aucune", "Oignons, Poivrons",              "1, 2, 4"],
        ["2", "Pizza Donair",        "Donair", "Mozza",   "Donair", "Oignons, Tomates fraîches",      "1, 2, 3, 4"],
        ["3", "Pizza Bœuf",          "Tomate", "Cheddar", "Bœuf",   "Oignons, Champignons",           "1, 2, 3, 4"],
        ["4", "Pizza Salami",        "Tomate", "Mixte",   "Salami", "—",                              "1, 2, 3"],
        ["5", "Pizza Végétarienne",  "Tomate", "Mixte",   "Aucune", "Poivrons, Oignons, Champignons", "1, 2, 4"],
    ],
    col_widths=[0.8, 3.8, 2.0, 2.5, 2.0, 4.8, 2.0],
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 6 — PLC
# ─────────────────────────────────────────────────────────────────────────────
heading1("6. INTÉGRATION PLC — ClickPLUS C2-03CPU-2")

heading2("6.1  Mapping I/O — Actionneurs")
body(
    "Le PLC ClickPLUS contrôle cinq actionneurs physiques sur la ligne de production. "
    "Chaque sortie Y est adressée via Modbus TCP depuis Ignition en écriture."
)
add_table(
    headers=["Broche PLC", "Adresse Modbus", "Adresse Ignition", "Actionneur"],
    rows=[
        ["Y1", "C8193", "[default]Pizza_Line/PLC/Convoyeur_Y1",         "Moteur convoyeur"],
        ["Y3", "C8195", "[default]Pizza_Line/PLC/Pompe_Sauce_Y3",       "Pompe sauce (tomate / donair)"],
        ["Y4", "C8196", "[default]Pizza_Line/PLC/Distrib_Fromage_Y4",   "Distributeur fromage"],
        ["Y5", "C8197", "[default]Pizza_Line/PLC/Distrib_Viande_Y5",    "Distributeur viande"],
        ["Y6", "C8198", "[default]Pizza_Line/PLC/Distrib_Condiments_Y6","Distributeur condiments"],
    ],
    col_widths=[2.5, 3.0, 7.5, 4.0],
)

body(
    "Le PLC intègre également deux entrées capteurs de proximité pour la détection physique "
    "de la pâte sur le convoyeur (X1 = Station 1, X2 = Sortie). En cas de détection, "
    "Ignition corrige la position virtuelle du convoyeur."
)

heading2("6.2  Capteurs ESP32 — RS-485 Modbus RTU")
body(
    "Trois microcontrôleurs ESP32 sont déployés, un par cuve de sauce. Chaque ESP32 exécute "
    "un firmware Modbus RTU Slave identique et est automatiquement configuré selon son "
    "adresse MAC au démarrage."
)
add_table(
    headers=["Slave ID", "Sauce", "DS PLC (Temp/Dist)", "HR Ignition", "Adresse MAC (exemple)"],
    rows=[
        ["1", "Sauce Tomate", "DS1 / DS2", "HR1 / HR2", "AA:BB:CC:DD:EE:01"],
        ["2", "Sauce Donair", "DS3 / DS4", "HR3 / HR4", "AA:BB:CC:DD:EE:02"],
        ["3", "Sauce BBQ",    "DS5 / DS6", "HR5 / HR6", "AA:BB:CC:DD:EE:03"],
    ],
    col_widths=[2.0, 3.0, 3.5, 3.0, 5.0],
)

heading3("Registres Modbus (FC03) par ESP32")
add_table(
    headers=["Registre", "Contenu", "Exemple", "Valeur sentinelle"],
    rows=[
        ["HR1 (Temp×10)", "Température sauce × 10", "725 → 72.5°C", "9999 = capteur absent"],
        ["HR2 (Dist_cm)", "Distance HC-SR04 (cm)",  "12 → 12 cm",   "999 = hors portée"],
    ],
    col_widths=[3.5, 4.5, 3.5, 5.0],
)

heading3("Câblage ESP32 (identique pour les 3 unités)")
add_table(
    headers=["GPIO", "Composant", "Description"],
    rows=[
        ["GPIO 4",       "DS18B20 (OneWire)", "Pull-up 4.7 kΩ vers 3.3 V"],
        ["GPIO 12",      "HC-SR04 TRIG",      "Déclenchement mesure ultrasonique"],
        ["GPIO 14",      "HC-SR04 ECHO",      "Réception écho"],
        ["GPIO 16",      "MAX485 RO (RX)",    "Réception RS-485"],
        ["GPIO 17",      "MAX485 DI (TX)",    "Émission RS-485"],
        ["GPIO 5",       "MAX485 DE + RE",    "Contrôle direction RS-485 (reliés ensemble)"],
        ["GPIO 25",      "LED Verte",         "Niveau ≥ 50% et température OK"],
        ["GPIO 26",      "LED Orange",        "20% ≤ Niveau < 50%"],
        ["GPIO 27",      "LED Rouge",         "Niveau < 20% ou température critique (clignotant)"],
    ],
    col_widths=[2.5, 4.0, 10.0],
)

heading3("Logique LED (comportement visuel)")
body("Température OK (< 85°C) :")
bullet("Niveau ≥ 50%      → LED Verte allumée", 1)
bullet("20% ≤ niveau < 50% → LED Orange allumée", 1)
bullet("Niveau < 20%      → LED Rouge allumée (fixe)", 1)
body("Température critique (≥ 85°C) :")
bullet("LED Rouge clignote à 500 ms — Verte et Orange éteintes", 1)

heading3("Calcul du niveau de cuve")
body("La formule de conversion distance → niveau est :")
p = doc.add_paragraph()
p.paragraph_format.left_indent = Cm(1.0)
run = p.add_run("Niveau (%) = max(0, min(100, (20 – distance_cm) / 15 × 100))")
run.font.name      = 'Courier New'
run.font.size      = Pt(10)
run.font.color.rgb = BLUE_DARK
body("Références : DIST_PLEIN = 5 cm (cuve pleine) | DIST_VIDE = 20 cm (cuve vide) | PLAGE = 15 cm")

heading3("Ladder PLC — Programmation MSG (CLICK Software)")
body("3 instructions MSG distinctes dans le ladder, déclenchées par le timer T1.DN :")
add_table(
    headers=["Instruction", "FC", "Slave", "Reg. début", "Count", "Destination PLC"],
    rows=[
        ["MSG1", "03", "1 (Tomate)", "1", "2", "DS1 (Temp×10), DS2 (Dist_cm)"],
        ["MSG2", "03", "2 (Donair)", "1", "2", "DS3 (Temp×10), DS4 (Dist_cm)"],
        ["MSG3", "03", "3 (BBQ)",    "1", "2", "DS5 (Temp×10), DS6 (Dist_cm)"],
    ],
    col_widths=[2.5, 1.0, 3.0, 2.5, 1.5, 6.0],
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 7 — ALARMES ET OEE
# ─────────────────────────────────────────────────────────────────────────────
heading1("7. ALARMES ET INDICATEURS DE PERFORMANCE (OEE)")

heading2("7.1  Système d'alarmes")
body(
    "Huit alarmes sont supervisées en temps réel par le timer Ignition et affichées "
    "dans la vue Vue_Alarmes. Un système d'acquittement global permet à l'opérateur "
    "de confirmer la prise en compte des alarmes actives."
)
add_table(
    headers=["Tag alarme", "Condition de déclenchement", "Priorité"],
    rows=[
        ["Temp_Sauce_Tomate_Basse",  "Température sauce Tomate < 65°C",                "Haute"],
        ["Temp_Sauce_Tomate_Haute",  "Température sauce Tomate > 85°C",                "Critique"],
        ["Temp_Sauce_Donair_Basse",  "Température sauce Donair < 60°C",                "Haute"],
        ["Temp_Sauce_Donair_Haute",  "Température sauce Donair > 80°C",                "Critique"],
        ["Niveau_Tomate_Critique",   "Niveau cuve sauce Tomate < 10%",                 "Critique"],
        ["Niveau_Donair_Critique",   "Niveau cuve sauce Donair < 10%",                 "Critique"],
        ["Niveau_Fromage_Critique",  "Niveau minimum fromage (tous types) < 10%",      "Haute"],
        ["Niveau_Viande_Critique",   "Niveau minimum viande (tous types) < 10%",       "Haute"],
    ],
    col_widths=[6.0, 7.5, 3.0],
)
body(
    "L'acquittement est géré via le tag [default]Pizza_Line/Alarmes/Last_Ack_ms (Int8). "
    "Un clic sur le bouton « ACQUITTER TOUTES » écrit l'horodatage courant dans ce tag."
)

heading2("7.2  OEE Performance")
body("La performance OEE est calculée selon la formule suivante :")
p = doc.add_paragraph()
p.paragraph_format.left_indent = Cm(1.0)
run = p.add_run("OEE_Performance (%) = min( 207.0 / Temps_Cycle_Moyen_sec × 100 ,  100 %)")
run.font.name      = 'Courier New'
run.font.size      = Pt(10)
run.font.color.rgb = BLUE_DARK
body(
    "Le cycle idéal de 207.0 secondes correspond au temps minimum théorique pour la "
    "recette la plus rapide (stations 1+2 uniquement : 414 ticks × 0.5 s)."
)
add_table(
    headers=["Tag de production", "Type", "Description"],
    rows=[
        ["Pizza_Count_Total",       "Int4",   "Nombre total de pizzas produites (toutes sessions)"],
        ["Pizza_Count_Shift",       "Int4",   "Nombre de pizzas produites depuis la dernière remise à zéro"],
        ["Temps_Cycle_Actuel_sec",  "Float8", "Durée du dernier cycle en secondes"],
        ["Temps_Cycle_Moyen_sec",   "Float8", "Moyenne glissante de tous les cycles"],
        ["Temps_Cycle_Min_sec",     "Float8", "Meilleur temps de cycle enregistré"],
        ["Temps_Cycle_Max_sec",     "Float8", "Pire temps de cycle enregistré"],
        ["OEE_Performance_Pct",     "Float8", "Indicateur OEE Performance (0–100%)"],
    ],
    col_widths=[5.5, 2.0, 9.0],
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 8 — HISTORIQUE
# ─────────────────────────────────────────────────────────────────────────────
heading1("8. HISTORIQUE DE PRODUCTION")

body(
    "Chaque pizza produite est enregistrée automatiquement dans une base de données SQLite "
    "(Pizza_History_DB) via l'API Ignition system.db. Cet historique est consultable dans "
    "la vue Vue_Historique de l'interface HMI."
)
heading2("Structure de la table pizza_history")
add_table(
    headers=["Colonne", "Type SQL", "Description"],
    rows=[
        ["id",         "INTEGER PK AUTOINCREMENT", "Identifiant unique"],
        ["ts",         "TEXT",                     "Horodatage (format yyyy-MM-dd HH:mm:ss)"],
        ["sauce_id",   "INTEGER",                  "ID sauce (1=Tomate, 2=Donair)"],
        ["fromage_id", "INTEGER",                  "ID fromage (1=Mozza … 4=Vegan)"],
        ["viande_id",  "INTEGER",                  "ID viande (0=Aucune … 3=Salami)"],
        ["condiments", "TEXT",                     "Condiments séparés par virgules"],
        ["cycle_sec",  "REAL",                     "Durée du cycle en secondes"],
    ],
    col_widths=[3.5, 5.5, 7.5],
)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 9 — DÉFIS
# ─────────────────────────────────────────────────────────────────────────────
heading1("9. DÉFIS RENCONTRÉS")

challenges = [
    ("Intégration Odoo → Ignition via MQTT",
     "La communication entre deux systèmes hétérogènes (ERP web Odoo et SCADA Ignition) "
     "a nécessité la mise en place d'un bus de messages MQTT avec gestion de fichier JSON "
     "intermédiaire et logique de statut (pending / processing / done)."),
    ("Synchronisation timer Ignition ↔ PLC physique",
     "Assurer la cohérence entre la position virtuelle du convoyeur simulée dans Ignition "
     "et les signaux physiques des capteurs de proximité PLC a requis une logique de "
     "correction de position (snapping) et de forçage de fin de cycle."),
    ("Gestion du mode hybride simulation / PLC réel",
     "Le système doit fonctionner en simulation pure (PLC_ENABLED = False) lorsque le "
     "PLC est absent, ou utiliser les valeurs réelles du PLC quand il est connecté, "
     "avec un fallback automatique par capteur si la valeur est hors plage."),
    ("Structure des bindings Perspective (propConfig)",
     "Les bindings Ignition Perspective doivent être déclarés dans propConfig (et non dans props), "
     "avec des expressions toStr() obligatoires sur toutes les propriétés de type string. "
     "Le non-respect de cette contrainte provoque des erreurs silencieuses dans le Designer."),
    ("Calcul de signature SHA-256 (resource.json)",
     "Chaque modification manuelle d'un fichier view.json impose de recalculer et mettre "
     "à jour le SHA-256 dans les champs signature et attributes.lastModificationSignature "
     "du fichier resource.json associé, sans quoi Ignition rejette le fichier."),
    ("Identification automatique des ESP32 par adresse MAC",
     "Pour utiliser un firmware commun aux 3 ESP32, un mécanisme d'auto-identification "
     "par adresse MAC a été développé : l'ESP32 lit sa MAC au démarrage et se configure "
     "automatiquement avec le Slave ID Modbus correspondant via la table MAC_TABLE."),
]

for title, desc in challenges:
    heading3(title)
    body(desc)

page_break()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 10 — RÉFÉRENCES
# ─────────────────────────────────────────────────────────────────────────────
heading1("10. RÉFÉRENCES")

refs = [
    "Inductive Automation — Ignition 8.x Documentation\n    https://docs.inductiveautomation.com",
    "AutomationDirect — CLICK PLUS PLC C2-03CPU-2\n    https://www.automationdirect.com/adc/shopping/catalog/programmable_controllers/click_plus_plcs_(stackable_micro_modular)/cpus",
    "Odoo 19 — Documentation technique\n    https://www.odoo.com/documentation/19.0",
    "Eclipse Mosquitto — MQTT Broker\n    https://mosquitto.org",
    "Espressif — ESP32 Technical Reference Manual\n    https://www.espressif.com/en/support/documents/technical-documents",
    "Dallas Semiconductor — DS18B20 Programmable Resolution Thermometer Datasheet\n    https://datasheets.maximintegrated.com/en/ds/DS18B20.pdf",
    "HC-SR04 Ultrasonic Sensor Datasheet\n    https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf",
    "Docker Inc. — Docker Compose Documentation\n    https://docs.docker.com/compose",
    "PostgreSQL Global Development Group — PostgreSQL 15\n    https://www.postgresql.org/docs/15",
    "Paul Stoffregen — OneWire Library for Arduino / ESP32\n    https://github.com/PaulStoffregen/OneWire",
]

for i, ref in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Cm(0.5)
    p.paragraph_format.space_after  = Pt(6)
    run = p.add_run(f"[{i}]  {ref}")
    run.font.size = Pt(10)

# ─────────────────────────────────────────────────────────────────────────────
# EN-TÊTES ET PIEDS DE PAGE
# ─────────────────────────────────────────────────────────────────────────────
add_header_footer()

# ─────────────────────────────────────────────────────────────────────────────
# SAUVEGARDE
# ─────────────────────────────────────────────────────────────────────────────
output = "C:/Program Files/Inductive Automation/Ignition/data/projects/Pizza_Line/RAPPORT PROJET/AIIA1015_Projet_Pizza_Line_IIoT_2026.docx"
doc.save(output)
print(f"Document généré : {output}")
