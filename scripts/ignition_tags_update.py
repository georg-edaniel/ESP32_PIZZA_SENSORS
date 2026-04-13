# ============================================================
# SCRIPT CONSOLE IGNITION — Tags capteurs (architecture hybride)
# ============================================================
# Exécuter dans Designer → Tools → Script Console
#
# ARCHITECTURE HYBRIDE :
#   ESP32 Tomate ──RS-232──→ PLC ──Ethernet──→ Ignition
#                             DS7 = Temp×10
#                             DS8 = Dist cm
#
#   ESP32 Donair ──WiFi──────────────────────→ Ignition
#   ESP32 BBQ    ──WiFi──────────────────────→ Ignition
#
# DEVICES À CRÉER DANS IGNITION GATEWAY AVANT CE SCRIPT :
#   Config → OPC-UA → Device Connections → Add Device → Modbus TCP
#
#   Nom            IP               Port  Unit ID  Zero-based
#   ─────────────────────────────────────────────────────────
#   ClickPLUS_PLC  192.168.10.200   502   1        Non
#   ESP32_Donair   192.168.10.211   502   1        Non
#   ESP32_BBQ      192.168.10.212   502   1        Non
#
# PLC CLICK Software — Modbus Master Setup :
#   Message Tomate (Port 1 RS-232) :
#     Slave ID=1  Slave Address=400001  Memory=DS
#     Master Address=DS7  Length=2  Trigger=T1
#
# Calcul niveau (HC-SR04 pointé vers le bas) :
#   DIST_PLEIN=5cm  DIST_VIDE=20cm  PLAGE=15cm
#   Niveau% = max(0, min(100, (20-dist)/15×100))
#   dist=999 → Niveau=-1.0 (capteur absent)
# ============================================================

OPC_SERVER  = "Ignition OPC UA Server"
DEVICE_PLC  = "ClickPLUS_PLC"
PLC_FOLDER  = "[default]Pizza_Line/PLC"
TEMP_FOLDER = "[default]Pizza_Line/Temperatures"
NIV_FOLDER  = "[default]Pizza_Line/Niveaux"

DIST_PLEIN = 5.0
DIST_VIDE  = 20.0
PLAGE      = DIST_VIDE - DIST_PLEIN   # 15.0
SEUIL_BAS  = 20.0
SEUIL_CRIT = 10.0

def opc_plc(addr):
    return "ns=1;s=[%s]%s" % (DEVICE_PLC, addr)

def opc_esp(device, addr):
    return "ns=1;s=[%s]%s" % (device, addr)

# ── Configuration sauces ──────────────────────────────────────────────────────
# source    : "plc" = lecture via PLC  |  "wifi" = lecture directe ESP32
# hr_temp   : adresse Holding Register pour la température
# hr_dist   : adresse Holding Register pour la distance
# device    : nom du device Ignition (ignoré si source="plc")

SAUCES = [
    {
        "nom"    : "Tomate",
        "source" : "wifi",             # WiFi direct → ESP32_Tomate
        "hr_temp": "HR1",
        "hr_dist": "HR2",
        "device" : "ESP32_Tomate",
    },
    {
        "nom"    : "Donair",
        "source" : "wifi",             # WiFi direct → ESP32_Donair
        "hr_temp": "HR1",
        "hr_dist": "HR2",
        "device" : "ESP32_Donair",
    },
    {
        "nom"    : "BBQ",
        "source" : "wifi",             # WiFi direct → ESP32_BBQ
        "hr_temp": "HR1",
        "hr_dist": "HR2",
        "device" : "ESP32_BBQ",
    },
]

# ── 1. Tags OPC directs ───────────────────────────────────────────────────────

plc_tags = []

for s in SAUCES:
    # Chemin OPC selon la source
    if s["source"] == "plc":
        path_temp = opc_plc(s["hr_temp"])
        path_dist = opc_plc(s["hr_dist"])
        src_label = "PLC %s (RS-232)" % s["hr_temp"]
    else:
        path_temp = opc_esp(s["device"], s["hr_temp"])
        path_dist = opc_esp(s["device"], s["hr_dist"])
        src_label = "%s HR1 (WiFi)" % s["device"]

    plc_tags += [
        {
            "name"         : "Temp_%s_x10" % s["nom"],
            "tagType"      : "OpcTag",
            "opcServer"    : OPC_SERVER,
            "opcItemPath"  : path_temp,
            "dataType"     : "Int2",
            "accessRights" : "Read_Only",
            "tooltip"      : "%s — Temp sauce %s ×10 (9999=absent)" % (
                src_label, s["nom"])
        },
        {
            "name"         : "Dist_%s_cm" % s["nom"],
            "tagType"      : "OpcTag",
            "opcServer"    : OPC_SERVER,
            "opcItemPath"  : path_dist,
            "dataType"     : "Int2",
            "accessRights" : "Read_Only",
            "tooltip"      : "Distance HC-SR04 cuve %s (cm, 999=hors portée)" % s["nom"]
        },
    ]

# Actionneurs — toujours via PLC Modbus TCP
plc_tags += [
    {
        "name": "Convoyeur_Y1",
        "tagType": "OpcTag", "opcServer": OPC_SERVER,
        "opcItemPath": opc_plc("C8193"), "dataType": "Boolean",
        "tooltip": "Y1 — Moteur convoyeur"
    },
    {
        "name": "Pompe_Sauce_Y3",
        "tagType": "OpcTag", "opcServer": OPC_SERVER,
        "opcItemPath": opc_plc("C8195"), "dataType": "Boolean",
        "tooltip": "Y3 — Pompe sauce"
    },
    {
        "name": "Distrib_Fromage_Y4",
        "tagType": "OpcTag", "opcServer": OPC_SERVER,
        "opcItemPath": opc_plc("C8196"), "dataType": "Boolean",
        "tooltip": "Y4 — Distributeur fromage"
    },
    {
        "name": "Distrib_Viande_Y5",
        "tagType": "OpcTag", "opcServer": OPC_SERVER,
        "opcItemPath": opc_plc("C8197"), "dataType": "Boolean",
        "tooltip": "Y5 — Distributeur viande"
    },
    {
        "name": "Distrib_Condiments_Y6",
        "tagType": "OpcTag", "opcServer": OPC_SERVER,
        "opcItemPath": opc_plc("C8198"), "dataType": "Boolean",
        "tooltip": "Y6 — Distributeur condiments"
    },
]

# ── 2. Tags expression — températures en °C ──────────────────────────────────
# 9999 → -99.9 (capteur absent, différent de 0°C)

temp_tags = []
for s in SAUCES:
    src = "[default]Pizza_Line/PLC/Temp_%s_x10" % s["nom"]
    temp_tags.append({
        "name"      : "Sauce_%s_C" % s["nom"],
        "tagType"   : "ExpressionTag",
        "dataType"  : "Float4",
        "expression": "if({%s} = 9999, -99.9, {%s} / 10.0)" % (src, src),
        "tooltip"   : "Température sauce %s en °C (-99.9=absent)" % s["nom"]
    })

# ── 3. Tags expression — niveaux % et alarmes ────────────────────────────────

niv_tags = []
for s in SAUCES:
    dist_tag = "[default]Pizza_Line/PLC/Dist_%s_cm"     % s["nom"]
    niv_tag  = "[default]Pizza_Line/Niveaux/Niveau_%s_pct" % s["nom"]

    expr_niv = (
        "if({%(d)s} >= 999, -1.0, "
        "max(0.0, min(100.0, (%(vide)s - {%(d)s}) / %(plage)s * 100.0)))"
    ) % {"d": dist_tag, "vide": DIST_VIDE, "plage": PLAGE}

    niv_tags += [
        {
            "name"      : "Niveau_%s_pct" % s["nom"],
            "tagType"   : "ExpressionTag",
            "dataType"  : "Float4",
            "expression": expr_niv,
            "tooltip"   : "Niveau cuve %s %% (0=vide 100=plein -1=absent)" % s["nom"]
        },
        {
            "name"      : "Alarme_Bas_%s" % s["nom"],
            "tagType"   : "ExpressionTag",
            "dataType"  : "Boolean",
            "expression": "{%(n)s} >= 0.0 && {%(n)s} < %(v)s" % {
                "n": niv_tag, "v": SEUIL_BAS},
            "tooltip"   : "True si niveau %s < %g%%" % (s["nom"], SEUIL_BAS)
        },
        {
            "name"      : "Alarme_Critique_%s" % s["nom"],
            "tagType"   : "ExpressionTag",
            "dataType"  : "Boolean",
            "expression": "{%(n)s} >= 0.0 && {%(n)s} < %(v)s" % {
                "n": niv_tag, "v": SEUIL_CRIT},
            "tooltip"   : "True si niveau %s < %g%% (critique)" % (s["nom"], SEUIL_CRIT)
        },
    ]

# ── Exécution ─────────────────────────────────────────────────────────────────

r1 = system.tag.configure(PLC_FOLDER,  plc_tags,  "o")
r2 = system.tag.configure(TEMP_FOLDER, temp_tags, "o")
r3 = system.tag.configure(NIV_FOLDER,  niv_tags,  "o")

print("=== Tags OPC ===");          print(r1)
print("=== Tags Températures ==="); print(r2)
print("=== Tags Niveaux ===");      print(r3)
print("")
print("Structure Tag Browser attendue :")
print("  Pizza_Line/PLC/")
print("    Temp_Tomate_x10  → PLC HR7  (RS-232)")
print("    Dist_Tomate_cm   → PLC HR8  (RS-232)")
print("    Temp_Donair_x10  → ESP32_Donair HR1  (WiFi)")
print("    Dist_Donair_cm   → ESP32_Donair HR2  (WiFi)")
print("    Temp_BBQ_x10     → ESP32_BBQ HR1     (WiFi)")
print("    Dist_BBQ_cm      → ESP32_BBQ HR2     (WiFi)")
print("    Convoyeur/Pompe/Distrib → PLC (Ethernet)")
print("  Pizza_Line/Temperatures/")
print("    Sauce_Tomate_C  Sauce_Donair_C  Sauce_BBQ_C")
print("  Pizza_Line/Niveaux/")
print("    Niveau_X_pct  Alarme_Bas_X  Alarme_Critique_X")
print("")
print("Diagnostic :")
print("  Temp_Tomate = Bad → PLC non connecté ou MSG RS-232 non configuré")
print("  Temp_Donair = Bad → ESP32_Donair non connecté (vérifier IP WiFi)")
print("  Temp_BBQ    = Bad → ESP32_BBQ non connecté")
print("  Valeur 9999       → DS18B20 déconnecté sur cet ESP32")
print("  Valeur 999        → HC-SR04 hors portée ou déconnecté")
