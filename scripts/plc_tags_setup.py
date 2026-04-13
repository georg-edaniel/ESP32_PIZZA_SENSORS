# ============================================================
# SCRIPT CONSOLE IGNITION — Création des tags OPC ClickPLUS
# ============================================================
# 1. Configurer le device Modbus TCP dans le Gateway AVANT d'exécuter ce script
#    Gateway → OPC-UA Server → Device Connections → Add Device
#    Type     : Modbus TCP
#    Name     : ClickPLUS_PLC
#    Host     : 192.168.10.200  (IP assignée au PLC)
#    Port     : 502
#    Unit ID  : 1
#
# 2. Coller ce script dans Script Console (Designer → Tools → Script Console)
#    et cliquer Execute.
#
# Adresses Modbus ClickPLUS C2-03CPU-2 (1-based) :
#   X1 = DI1  | X2 = DI2
#   Y1 = C8193 | Y3 = C8195 | Y4 = C8196 | Y5 = C8197 | Y6 = C8198
#   DS2 = HR2 (Temp Tomate ×10 depuis Arduino)
#   DS3 = HR3 (Temp Donair  ×10 depuis Arduino)
# ============================================================

OPC_SERVER = "Ignition OPC-UA Server"
DEVICE     = "ClickPLUS_PLC"
FOLDER     = "[default]Pizza_Line/PLC"

def opc_path(addr):
    return "ns=1;s=[%s]%s" % (DEVICE, addr)

tags = [
    # ── Entrées digitales (capteurs ultrasoniques) ──────────────────
    {
        "name": "Capteur_S1",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("DI1"),
        "dataType": "Boolean",
        "accessRights": "Read_Only",
        "tooltip": "Ultrasonic X1 — détection pâte station 1 (~80cm)"
    },
    {
        "name": "Capteur_Exit",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("DI2"),
        "dataType": "Boolean",
        "accessRights": "Read_Only",
        "tooltip": "Ultrasonic X2 — détection sortie convoyeur (~370cm)"
    },
    # ── Sorties digitales (actionneurs) ────────────────────────────
    {
        "name": "Convoyeur_Y1",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("C8193"),
        "dataType": "Boolean",
        "tooltip": "Y1 — Moteur convoyeur"
    },
    {
        "name": "Pompe_Sauce_Y3",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("C8195"),
        "dataType": "Boolean",
        "tooltip": "Y3 — Pompe sauce (tomate ou donair)"
    },
    {
        "name": "Distrib_Fromage_Y4",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("C8196"),
        "dataType": "Boolean",
        "tooltip": "Y4 — Distributeur fromage"
    },
    {
        "name": "Distrib_Viande_Y5",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("C8197"),
        "dataType": "Boolean",
        "tooltip": "Y5 — Distributeur viande"
    },
    {
        "name": "Distrib_Condiments_Y6",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("C8198"),
        "dataType": "Boolean",
        "tooltip": "Y6 — Distributeur condiments"
    },
    # ── Registres holding (températures Arduino → C2-DCM → DS) ────
    {
        "name": "Temp_Tomate_x10",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("HR2"),
        "dataType": "Int2",
        "accessRights": "Read_Only",
        "tooltip": "DS2 — Température sauce tomate × 10 (ex: 725 = 72.5°C)"
    },
    {
        "name": "Temp_Donair_x10",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("HR3"),
        "dataType": "Int2",
        "accessRights": "Read_Only",
        "tooltip": "DS3 — Température sauce donair × 10 (ex: 672 = 67.2°C)"
    },
    # ── Registre statut PLC (optionnel, pour debug) ────────────────
    {
        "name": "PLC_Heartbeat",
        "tagType": "OpcTag",
        "opcServer": OPC_SERVER,
        "opcItemPath": opc_path("HR1"),
        "dataType": "Int2",
        "accessRights": "Read_Only",
        "tooltip": "DS1 — Compteur incrémenté par le PLC à chaque scan (santé connexion)"
    },
]

result = system.tag.configure(FOLDER, tags, "o")
print("Tags créés/mis à jour :", result)
print("Vérifier sous [default]Pizza_Line/PLC/ dans le Tag Browser")
print("")
print("ATTENTION : Si les tags affichent 'Bad_NotFound',")
print("  → Vérifier que le device 'ClickPLUS_PLC' est bien configuré dans le Gateway")
print("  → Vérifier l'IP et la connectivité réseau (ping 192.168.10.200)")
print("  → Vérifier que le PLC est sous tension et en mode RUN")
