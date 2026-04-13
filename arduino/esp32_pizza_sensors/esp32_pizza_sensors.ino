/*
 * Pizza Line — ESP32 Sauce Monitor (WiFi + Modbus TCP)
 * =====================================================
 * Chaque ESP32 se connecte au WiFi et expose un serveur
 * Modbus TCP sur le port 502. Ignition lit directement
 * chaque ESP32 sans passer par le PLC.
 *
 * ÉTAPE 1 — Configurer WiFi et MACs :
 *   1. Renseigner WIFI_SSID et WIFI_PASSWORD
 *   2. Flasher ce firmware sur chaque ESP32
 *   3. Ouvrir Serial Monitor (115200 baud)
 *   4. Copier la ligne [MAC] XX:XX:XX:XX:XX:XX
 *   5. Remplir MAC_TABLE avec les vraies MACs + IPs
 *   6. Reflaher les 3 ESP32
 *
 * ÉTAPE 2 — Ajouter 3 devices dans Ignition Gateway :
 *   Config → OPC-UA → Device Connections → Add Device → Modbus TCP
 *   ESP32_Tomate : IP 192.168.10.210  port 502
 *   ESP32_Donair : IP 192.168.10.211  port 502
 *   ESP32_BBQ    : IP 192.168.10.212  port 502
 *
 * Registres Holding (FC03) — 2 par ESP32 :
 *   HR1 : Température × 10  (9999 = capteur absent)
 *   HR2 : Distance     cm   (999  = hors portée)
 *
 * Câblage (identique pour les 3 ESP32) :
 *   GPIO  4 → DS18B20 Data  (pull-up 4.7kΩ → 3V3)
 *   GPIO 13 → HC-SR04 TRIG
 *   GPIO 14 → HC-SR04 ECHO  (via diviseur 1kΩ/2kΩ)
 *   GPIO 25 → LED Verte     (220Ω → GND)
 *   GPIO 26 → LED Orange    (220Ω → GND)
 *   GPIO 27 → LED Rouge     (220Ω → GND)
 *   Alimentation via USB — pas de MAX485 requis
 *
 * PLC CLICK Software — supprimer les rungs MSG :
 *   Le PLC n'est plus nécessaire pour les capteurs.
 *   Garder uniquement : [SC1]──[END]
 *
 * Bibliothèques (Arduino IDE Library Manager) :
 *   • OneWire           (Paul Stoffregen)
 *   • DallasTemperature (Miles Burton)
 */

#include <Arduino.h>
#include <WiFi.h>
#include "esp_mac.h"
#include <OneWire.h>
#include <DallasTemperature.h>

// ════════════════════════════════════════════════════════════════
// CONFIGURATION WIFI   ← MODIFIER
// ════════════════════════════════════════════════════════════════
const char* WIFI_SSID = "VotreSSID";       // ← nom de votre réseau WiFi
const char* WIFI_PASS = "VotreMotDePasse"; // ← mot de passe WiFi

// ════════════════════════════════════════════════════════════════
// TABLE MAC → SAUCE + IP STATIQUE   ← MODIFIER après 1er flash
// ════════════════════════════════════════════════════════════════
struct SauceConfig {
    uint8_t    mac[6];
    const char name[10];
    IPAddress  ip;
};

const IPAddress GATEWAY(192, 168, 10, 1);    // ← votre routeur
const IPAddress SUBNET (255, 255, 255, 0);

const SauceConfig MAC_TABLE[] = {
    { {0xB0,0xA7,0x32,0x27,0xD4,0x48}, "Donair", IPAddress(192,168,10,211) },
    { {0x24,0xDC,0xC3,0x99,0x64,0x04}, "BBQ",    IPAddress(192,168,10,212) },
    { {0xB0,0xA7,0x32,0x28,0x9E,0x58}, "Tomate", IPAddress(192,168,10,210) },
};
const uint8_t MAC_COUNT = sizeof(MAC_TABLE) / sizeof(MAC_TABLE[0]);

// ════════════════════════════════════════════════════════════════
// PARAMÈTRES CAPTEURS
// ════════════════════════════════════════════════════════════════
#define DIST_PLEIN_CM   5
#define DIST_VIDE_CM   20
#define PLAGE_CM       (DIST_VIDE_CM - DIST_PLEIN_CM)

#define NIVEAU_OK_PCT  50
#define NIVEAU_BAS_PCT 20
#define TEMP_CRIT_C    85.0f

// ════════════════════════════════════════════════════════════════
// PINS
// ════════════════════════════════════════════════════════════════
#define PIN_ONEWIRE  4
#define PIN_TRIG    13
#define PIN_ECHO    14
#define LED_VERT    25
#define LED_ORANGE  26
#define LED_ROUGE   27

// ════════════════════════════════════════════════════════════════
// MODBUS TCP (port 502, FC03 uniquement)
// ════════════════════════════════════════════════════════════════
#define MODBUS_PORT 502
#define NUM_REGS    2    // HR1=Temp×10  HR2=Dist_cm

WiFiServer mbServer(MODBUS_PORT);
uint16_t   regs[NUM_REGS] = { 9999, 999 };
WiFiClient mbClient;  // connexion persistante

void handleModbusTCP() {
    // Accepter nouveau client si aucun actif
    if (!mbClient || !mbClient.connected()) {
        mbClient = mbServer.available();
        if (!mbClient) return;
    }

    if (mbClient.available() < 12) return;

    uint8_t req[12];
    mbClient.read(req, 12);

    // Valider : Protocol ID = 0x0000, FC = 0x03
    if (req[2] != 0 || req[3] != 0 || req[7] != 0x03) return;

    uint16_t transId = ((uint16_t)req[0] << 8) | req[1];
    uint8_t  unitId  = req[6];
    uint16_t addr    = ((uint16_t)req[8]  << 8) | req[9];
    uint16_t count   = ((uint16_t)req[10] << 8) | req[11];

    if (addr + count > NUM_REGS) return;

    // Construire la réponse Modbus TCP
    uint8_t  resp[9 + NUM_REGS * 2];
    uint16_t pduLen = 3 + count * 2;
    resp[0] = transId >> 8;  resp[1] = transId & 0xFF;
    resp[2] = 0;             resp[3] = 0;
    resp[4] = pduLen >> 8;   resp[5] = pduLen & 0xFF;
    resp[6] = unitId;
    resp[7] = 0x03;
    resp[8] = (uint8_t)(count * 2);
    for (uint16_t i = 0; i < count; i++) {
        resp[9 + i*2]     = regs[addr + i] >> 8;
        resp[9 + i*2 + 1] = regs[addr + i] & 0xFF;
    }

    mbClient.write(resp, 9 + count * 2);
    mbClient.flush();
    // Connexion maintenue — pas de client.stop()
}

// ════════════════════════════════════════════════════════════════
// DS18B20
// ════════════════════════════════════════════════════════════════
OneWire          ow(PIN_ONEWIRE);
DallasTemperature ds(&ow);
DeviceAddress    dsAddr;
bool             dsFound = false;

// ════════════════════════════════════════════════════════════════
// HC-SR04
// ════════════════════════════════════════════════════════════════
uint16_t measureCm() {
    digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(2);
    digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
    digitalWrite(PIN_TRIG, LOW);
    unsigned long us = pulseIn(PIN_ECHO, HIGH, 30000UL);
    if (us == 0) return 999;
    uint16_t cm = (uint16_t)(us / 58UL);
    return (cm > 400) ? 999 : cm;
}

float niveauPct(uint16_t dist) {
    if (dist >= 999) return -1.0f;
    float p = (float)(DIST_VIDE_CM - (int)dist) / PLAGE_CM * 100.0f;
    return (p < 0) ? 0 : (p > 100) ? 100 : p;
}

// ════════════════════════════════════════════════════════════════
// LEDs
// ════════════════════════════════════════════════════════════════
static uint32_t lastBlink  = 0;
static bool     blinkState = false;

void updateLEDs() {
    float tempC   = (regs[0] != 9999) ? regs[0] / 10.0f : -999.0f;
    bool  crit    = (tempC >= TEMP_CRIT_C);
    float pct     = niveauPct(regs[1]);

    if (crit) {
        if (millis() - lastBlink >= 500) { lastBlink = millis(); blinkState = !blinkState; }
        digitalWrite(LED_VERT,   LOW);
        digitalWrite(LED_ORANGE, LOW);
        digitalWrite(LED_ROUGE,  blinkState ? HIGH : LOW);
        return;
    }
    digitalWrite(LED_VERT,   (pct >= NIVEAU_OK_PCT)                          ? HIGH : LOW);
    digitalWrite(LED_ORANGE, (pct >= NIVEAU_BAS_PCT && pct < NIVEAU_OK_PCT)  ? HIGH : LOW);
    digitalWrite(LED_ROUGE,  (pct >= 0.0f           && pct < NIVEAU_BAS_PCT) ? HIGH : LOW);
}

// ════════════════════════════════════════════════════════════════
// WIFI — connexion + reconnexion automatique
// ════════════════════════════════════════════════════════════════
void connectWiFi(const IPAddress& staticIP) {
    WiFi.mode(WIFI_STA);
    WiFi.config(staticIP, GATEWAY, SUBNET);
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    Serial.printf("[WiFi] Connexion à %s", WIFI_SSID);
    unsigned long t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) {
        delay(500); Serial.print(".");
    }
    if (WiFi.status() == WL_CONNECTED) {
        Serial.printf("\n[WiFi] Connecté — IP : %s\n", WiFi.localIP().toString().c_str());
    } else {
        Serial.println("\n[WiFi] ÉCHEC — vérifier SSID/mot de passe");
    }
}

// ════════════════════════════════════════════════════════════════
// SETUP
// ════════════════════════════════════════════════════════════════
IPAddress myIP;

void setup() {
    Serial.begin(115200);
    delay(200);

    // Lecture MAC + identification
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_WIFI_STA);
    Serial.printf("\n[MAC] %02X:%02X:%02X:%02X:%02X:%02X\n",
        mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);

    const char* sauceName = "Inconnue";
    myIP = IPAddress(192, 168, 10, 210); // IP par défaut si MAC non trouvée

    for (uint8_t i = 0; i < MAC_COUNT; i++) {
        if (memcmp(mac, MAC_TABLE[i].mac, 6) == 0) {
            sauceName = MAC_TABLE[i].name;
            myIP      = MAC_TABLE[i].ip;
            Serial.printf("[CONFIG] Sauce: %s  |  IP: %s\n",
                sauceName, myIP.toString().c_str());
            break;
        }
    }
    if (String(sauceName) == "Inconnue") {
        Serial.println("[!] MAC non trouvée → IP par défaut 192.168.10.210");
        Serial.println("    Copier la MAC ci-dessus dans MAC_TABLE et reflaher.");
    }

    // LEDs — test visuel
    for (int p : {LED_VERT, LED_ORANGE, LED_ROUGE}) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
    for (int p : {LED_VERT, LED_ORANGE, LED_ROUGE}) { digitalWrite(p, HIGH); delay(300); digitalWrite(p, LOW); }

    // HC-SR04
    pinMode(PIN_TRIG, OUTPUT); digitalWrite(PIN_TRIG, LOW);
    pinMode(PIN_ECHO, INPUT);

    // DS18B20
    ds.begin();
    dsFound = ds.getAddress(dsAddr, 0);
    if (dsFound) {
        ds.setResolution(dsAddr, 10);
        Serial.printf("[DS18B20] %02X%02X%02X%02X%02X%02X%02X%02X\n",
            dsAddr[0],dsAddr[1],dsAddr[2],dsAddr[3],
            dsAddr[4],dsAddr[5],dsAddr[6],dsAddr[7]);
    } else {
        Serial.println("[DS18B20] NON TROUVÉ — vérifier câblage GPIO 4");
    }

    // WiFi + serveur Modbus TCP
    connectWiFi(myIP);
    mbServer.begin();
    Serial.printf("[MODBUS TCP] Serveur actif sur port %d\n", MODBUS_PORT);
}

// ════════════════════════════════════════════════════════════════
// LOOP
// ════════════════════════════════════════════════════════════════
unsigned long nextSensor   = 0;
unsigned long nextWifiCheck = 0;

void loop() {
    // Reconnexion WiFi automatique
    if (millis() - nextWifiCheck > 10000) {
        nextWifiCheck = millis();
        if (WiFi.status() != WL_CONNECTED) {
            Serial.println("[WiFi] Déconnecté — reconnexion...");
            connectWiFi(myIP);
        }
    }

    handleModbusTCP();   // répondre aux requêtes Ignition
    updateLEDs();        // mise à jour LEDs non-bloquante

    if (millis() < nextSensor) return;
    nextSensor = millis() + 500;

    // Température DS18B20
    if (dsFound) {
        ds.requestTemperatures();
        float t = ds.getTempC(dsAddr);
        regs[0] = (t > -50.0f && t != DEVICE_DISCONNECTED_C)
                  ? (uint16_t)(t * 10.0f + 0.5f) : 9999;
    } else {
        regs[0] = 9999;
    }

    // Distance HC-SR04
    regs[1] = measureCm();

    // Debug Serial
    float pct = niveauPct(regs[1]);
    Serial.printf("T: %s°C  Dist: %d cm  Niv: %s%%  WiFi: %s\n",
        regs[0] != 9999 ? String(regs[0]/10.0f,1).c_str() : "ERR",
        regs[1],
        pct >= 0 ? String(pct,0).c_str() : "ERR",
        WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString().c_str() : "DÉCONNECTÉ");
}
