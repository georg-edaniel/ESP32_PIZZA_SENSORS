/*
 * Pizza Line — ESP32 Sauce Monitor RS-232 (Modbus RTU)
 * =====================================================
 * Pour l'ESP32 connecté au port RS-232 du ClickPLUS via module MAX232.
 * Les 2 autres ESP32 utilisent le firmware WiFi (esp32_pizza_sensors.ino).
 *
 * RS-232 est FULL-DUPLEX → pas de pin DE/RE requis.
 * Le module MAX232 convertit les niveaux ±12V RS-232 ↔ 3.3V TTL ESP32.
 *
 * Registres Holding FC03 :
 *   HR1 : Température × 10  (9999 = capteur absent)
 *   HR2 : Distance     cm   (999  = hors portée)
 *
 * Câblage MAX232 ↔ ESP32 :
 *   MAX232 T1IN  ←── ESP32 GPIO17 (TX)
 *   MAX232 R1OUT ──→ ESP32 GPIO16 (RX)
 *   MAX232 VCC   ←── ESP32 VIN   (5V USB)
 *   MAX232 GND   ←── ESP32 GND
 *   MAX232 T1OUT ──→ PLC RS-232 RX
 *   MAX232 R1IN  ←── PLC RS-232 TX
 *   MAX232 GND   ──→ PLC RS-232 GND
 *   (4 condensateurs 1µF entre broches 1-3, 4-5, 2-VCC, 6-GND si module nu)
 *
 * Câblage capteurs (identique firmware WiFi) :
 *   GPIO  4 → DS18B20 Data  (pull-up 4.7kΩ → 3V3)
 *   GPIO 13 → HC-SR04 TRIG
 *   GPIO 14 → HC-SR04 ECHO  (diviseur 1kΩ/2kΩ)
 *   GPIO 25 → LED Verte     (220Ω → GND)
 *   GPIO 26 → LED Orange    (220Ω → GND)
 *   GPIO 27 → LED Rouge     (220Ω → GND)
 *
 * ClickPLUS CLICK Software :
 *   Port 1 → RS-232 Modbus Master → 9600 8N1
 *   Modbus Master Setup → Message 4 :
 *     Slave ID      : 1
 *     Slave Address : 400001
 *     Memory        : DS
 *     Master Address: DS7      ← DS7=Temp, DS8=Dist
 *     Length        : 2
 *     Trigger       : T1
 *
 * Bibliothèques :
 *   • OneWire           (Paul Stoffregen)
 *   • DallasTemperature (Miles Burton)
 */

#include <Arduino.h>
#include <OneWire.h>
#include <DallasTemperature.h>

// ════════════════════════════════════════════════════════════════
// CONFIGURATION
// ════════════════════════════════════════════════════════════════
#define SLAVE_ID   1       // ID Modbus de cet ESP32 (unique sur le bus RS-232)
#define BAUD       9600    // Doit correspondre à la config Port 1 du PLC

// Sauce identifiée par ce firmware
#define SAUCE_NOM  "Tomate"   // ← changer si ce n'est pas Tomate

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
#define RS232_RX    16     // MAX232 R1OUT → ESP32
#define RS232_TX    17     // ESP32 → MAX232 T1IN
// Pas de pin DE/RE — RS-232 est full-duplex

#define PIN_ONEWIRE  4
#define PIN_TRIG    13
#define PIN_ECHO    14
#define LED_VERT    25
#define LED_ORANGE  26
#define LED_ROUGE   27

// ════════════════════════════════════════════════════════════════
// MODBUS RTU (FC03 — RS-232 full-duplex, pas de contrôle direction)
// ════════════════════════════════════════════════════════════════
#define NUM_REGS 2

HardwareSerial rs232(2);   // UART2 : GPIO 16 RX / 17 TX
uint16_t regs[NUM_REGS] = { 9999, 999 };

uint16_t crc16(const uint8_t *b, uint8_t n) {
    uint16_t c = 0xFFFF;
    while (n--) {
        c ^= *b++;
        for (uint8_t i = 0; i < 8; i++)
            c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1;
    }
    return c;
}

static uint8_t  rxBuf[32];
static uint8_t  rxLen     = 0;
static uint32_t lastByteUs = 0;

void handleModbus() {
    while (rs232.available()) {
        rxBuf[rxLen++] = (uint8_t)rs232.read();
        lastByteUs = micros();
        if (rxLen >= sizeof(rxBuf)) rxLen = 0;
    }
    if (rxLen < 8 || micros() - lastByteUs < 4000UL) return;

    uint8_t n = rxLen;
    rxLen = 0;

    if (rxBuf[0] != SLAVE_ID || rxBuf[1] != 0x03) return;
    uint16_t rxCrc = ((uint16_t)rxBuf[n-1] << 8) | rxBuf[n-2];
    if (crc16(rxBuf, n - 2) != rxCrc) return;

    uint16_t addr  = ((uint16_t)rxBuf[2] << 8) | rxBuf[3];
    uint16_t count = ((uint16_t)rxBuf[4] << 8) | rxBuf[5];
    if (addr + count > NUM_REGS) return;

    // Construire et envoyer la réponse (pas de toggle DE/RE)
    uint8_t resp[5 + NUM_REGS * 2];
    resp[0] = SLAVE_ID;
    resp[1] = 0x03;
    resp[2] = (uint8_t)(count * 2);
    for (uint16_t i = 0; i < count; i++) {
        resp[3 + i*2]     = regs[addr + i] >> 8;
        resp[3 + i*2 + 1] = regs[addr + i] & 0xFF;
    }
    uint16_t rc = crc16(resp, 3 + count*2);
    resp[3 + count*2]     = rc & 0xFF;
    resp[3 + count*2 + 1] = rc >> 8;

    rs232.write(resp, 5 + count*2);
    rs232.flush();
}

// ════════════════════════════════════════════════════════════════
// DS18B20
// ════════════════════════════════════════════════════════════════
OneWire           ow(PIN_ONEWIRE);
DallasTemperature ds(&ow);
DeviceAddress     dsAddr;
bool              dsFound = false;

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
    float tempC = (regs[0] != 9999) ? regs[0] / 10.0f : -999.0f;
    bool  crit  = (tempC >= TEMP_CRIT_C);
    float pct   = niveauPct(regs[1]);

    if (crit) {
        if (millis() - lastBlink >= 500) { lastBlink = millis(); blinkState = !blinkState; }
        digitalWrite(LED_VERT,   LOW);
        digitalWrite(LED_ORANGE, LOW);
        digitalWrite(LED_ROUGE,  blinkState ? HIGH : LOW);
        return;
    }
    digitalWrite(LED_VERT,   (pct >= NIVEAU_OK_PCT)                         ? HIGH : LOW);
    digitalWrite(LED_ORANGE, (pct >= NIVEAU_BAS_PCT && pct < NIVEAU_OK_PCT) ? HIGH : LOW);
    digitalWrite(LED_ROUGE,  (pct >= 0.0f          && pct < NIVEAU_BAS_PCT) ? HIGH : LOW);
}

// ════════════════════════════════════════════════════════════════
// SETUP
// ════════════════════════════════════════════════════════════════
void setup() {
    Serial.begin(115200);

    // RS-232 Modbus RTU (UART2, full-duplex, pas de DE/RE)
    rs232.begin(BAUD, SERIAL_8N1, RS232_RX, RS232_TX);

    // HC-SR04
    pinMode(PIN_TRIG, OUTPUT); digitalWrite(PIN_TRIG, LOW);
    pinMode(PIN_ECHO, INPUT);

    // LEDs — test visuel
    for (int p : {LED_VERT, LED_ORANGE, LED_ROUGE}) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
    for (int p : {LED_VERT, LED_ORANGE, LED_ROUGE}) { digitalWrite(p, HIGH); delay(300); digitalWrite(p, LOW); }

    // DS18B20
    ds.begin();
    dsFound = ds.getAddress(dsAddr, 0);
    if (dsFound) {
        ds.setResolution(dsAddr, 10);
        Serial.printf("[DS18B20] Trouvé\n");
    } else {
        Serial.println("[DS18B20] NON TROUVÉ");
    }

    Serial.printf("[RS-232] Sauce %s — Slave ID=%d — %d baud\n",
        SAUCE_NOM, SLAVE_ID, BAUD);
}

// ════════════════════════════════════════════════════════════════
// LOOP
// ════════════════════════════════════════════════════════════════
unsigned long nextSensor = 0;

void loop() {
    handleModbus();
    updateLEDs();

    if (millis() < nextSensor) return;
    nextSensor = millis() + 500;

    if (dsFound) {
        ds.requestTemperatures();
        float t = ds.getTempC(dsAddr);
        regs[0] = (t > -50.0f && t != DEVICE_DISCONNECTED_C)
                  ? (uint16_t)(t * 10.0f + 0.5f) : 9999;
    } else {
        regs[0] = 9999;
    }

    regs[1] = measureCm();

    float pct = niveauPct(regs[1]);
    Serial.printf("[%s] T: %s°C  Dist: %d cm  Niv: %s%%\n",
        SAUCE_NOM,
        regs[0] != 9999 ? String(regs[0]/10.0f,1).c_str() : "ERR",
        regs[1],
        pct >= 0 ? String(pct,0).c_str() : "ERR");
}
