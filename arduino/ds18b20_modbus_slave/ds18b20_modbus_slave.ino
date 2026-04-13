/*
 * DS18B20 → Modbus RTU Slave pour ClickPLUS C2-DCM
 * ==================================================
 * Connexion RS-485 :
 *   MAX485 (ou équivalent) :
 *     A/B     → bornes RS-485 du C2-DCM
 *     DI      → Arduino TX (pin 1)
 *     RO      → Arduino RX (pin 0)
 *     DE + RE → Arduino pin 2 (direction TX)
 *
 * DS18B20 (1-Wire) :
 *   Sensor 1 (sauce tomate) → Arduino pin 4, résistance pull-up 4.7kΩ vers 5V
 *   Sensor 2 (sauce donair) → Arduino pin 5, résistance pull-up 4.7kΩ vers 5V
 *
 * Registres Modbus (Holding Registers, FC03) :
 *   Register 0 (= DS2 dans ClickPLUS) → Temp Tomate × 10  (ex: 725 = 72.5°C)
 *   Register 1 (= DS3 dans ClickPLUS) → Temp Donair × 10  (ex: 672 = 67.2°C)
 *
 * Slave ID : 1  |  Baud : 9600 8N1  |  RS-485
 *
 * Bibliothèques requises (Library Manager Arduino IDE) :
 *   - "ModbusSlave" by yaacov arazi (v1.x) : https://github.com/yaacov/ArduinoModbusSlave
 *     ou "SimpleModbusSlave" selon disponibilité
 *   - "OneWire" by Paul Stoffregen
 *   - "DallasTemperature" by Miles Burton
 *
 * Config C2-DCM (CLICK Software) :
 *   Port RS-485 → Modbus Master → Baud 9600 8N1
 *   MSG instruction toutes les 500ms → FC03, Slave=1, StartReg=1, Count=2, Dest=DS2
 * ==================================================
 */

#include <OneWire.h>
#include <DallasTemperature.h>
#include <ModbusSlave.h>

// ── Broches ──────────────────────────────────────
#define PIN_ONE_WIRE_1    4    // DS18B20 capteur 1 (tomate)
#define PIN_ONE_WIRE_2    5    // DS18B20 capteur 2 (donair)
#define PIN_RS485_DIR     2    // MAX485 DE/RE direction
#define MODBUS_SLAVE_ID   1
#define MODBUS_BAUD       9600

// ── Registres Modbus ─────────────────────────────
#define REG_TEMP_TOMATE   0    // HR1 → DS2 ClickPLUS
#define REG_TEMP_DONAIR   1    // HR2 → DS3 ClickPLUS
#define NUM_REGISTERS     2

uint16_t holdingRegisters[NUM_REGISTERS] = {0, 0};

// ── Capteurs 1-Wire ──────────────────────────────
OneWire wire1(PIN_ONE_WIRE_1);
OneWire wire2(PIN_ONE_WIRE_2);
DallasTemperature sensor1(&wire1);
DallasTemperature sensor2(&wire2);

// ── Modbus ───────────────────────────────────────
Modbus slave(MODBUS_SLAVE_ID, PIN_RS485_DIR);

// Callback lecture registres (FC03)
uint8_t readHoldingRegisters(uint8_t fc, uint16_t address, uint16_t length) {
    for (uint16_t i = 0; i < length; i++) {
        if ((address + i) < NUM_REGISTERS) {
            slave.writeRegisterToBuffer(i, holdingRegisters[address + i]);
        } else {
            slave.writeRegisterToBuffer(i, 0);
        }
    }
    return STATUS_OK;
}

unsigned long lastRead = 0;
#define READ_INTERVAL_MS 1000   // Lecture DS18B20 toutes les 1 seconde

void setup() {
    sensor1.begin();
    sensor2.begin();
    sensor1.setResolution(12);  // 12-bit = 0.0625°C résolution
    sensor2.setResolution(12);

    // Modbus RTU sur Serial (0/1) à 9600 baud
    slave.begin(MODBUS_BAUD);
    slave.cbVector[CB_READ_HOLDING_REGISTERS] = readHoldingRegisters;
}

void loop() {
    // Mise à jour des capteurs chaque seconde
    if (millis() - lastRead >= READ_INTERVAL_MS) {
        lastRead = millis();

        sensor1.requestTemperatures();
        sensor2.requestTemperatures();

        float t1 = sensor1.getTempCByIndex(0);
        float t2 = sensor2.getTempCByIndex(0);

        // DEVICE_DISCONNECTED_C = -127.0 si capteur absent
        if (t1 != DEVICE_DISCONNECTED_C && t1 > -50.0) {
            holdingRegisters[REG_TEMP_TOMATE] = (uint16_t)(t1 * 10.0 + 0.5);
        }
        // Sinon garder la dernière valeur valide (pas de 0 intempestif)

        if (t2 != DEVICE_DISCONNECTED_C && t2 > -50.0) {
            holdingRegisters[REG_TEMP_DONAIR] = (uint16_t)(t2 * 10.0 + 0.5);
        }
    }

    // Traiter les requêtes Modbus entrantes
    slave.poll();
}
