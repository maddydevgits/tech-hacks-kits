#include <Wire.h>
#include <WiFi.h>
#include <ThingSpeak.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "MAX30105.h"
#include "heartRate.h"
#include "spo2_algorithm.h"

// OLED Display configuration
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define SCREEN_ADDRESS 0x3C

// OLED Display object
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// WiFi credentials - UPDATE THESE!
const char* ssid = "Mad";
const char* password = "123madhu";

// ThingSpeak configuration - UPDATE THESE!
unsigned long myChannelNumber = 3090589;  // Replace with your channel ID
const char* myWriteAPIKey = "366K0FK6VVIKJD53";  // Replace with your write API key

// WiFi client
WiFiClient client;

// MAX30105 sensor
MAX30105 particleSensor;

// Heart rate variables
const byte RATE_SIZE = 4;
byte rates[RATE_SIZE];
byte rateSpot = 0;
long lastBeat = 0;
float beatsPerMinute;
int beatAvg;

// SpO2 calculation buffers
uint32_t irBuffer[100];
uint32_t redBuffer[100];
int bufferLength = 100;

// Sensor readings
int32_t spo2;
int8_t validSPO2;
int32_t heartRate;
int8_t validHeartRate;
float tempC;
float tempF;

// Timing
unsigned long lastThingSpeakUpload = 0;
const unsigned long UPLOAD_INTERVAL = 15000; // Upload every 15 seconds

// Display variables
unsigned long lastDisplayUpdate = 0;
const unsigned long DISPLAY_UPDATE_INTERVAL = 1000; // Update display every 1 second
bool displayInitialized = false;

void setup() {
  Serial.begin(115200);
  
  // Initialize OLED Display
  if (!display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {
    Serial.println(F("SSD1306 allocation failed"));
    for (;;);
  }
  
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(F("Initializing..."));
  display.display();
  delay(1000);
  
  displayInitialized = true;
  
  // Show welcome screen
  showWelcomeScreen();
  
  // Initialize WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  
  // Show WiFi connection status on display
  display.clearDisplay();
  display.setCursor(0, 0);
  display.println(F("Connecting to WiFi"));
  display.display();
  
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    display.print(".");
    display.display();
  }
  
  Serial.println();
  Serial.println("WiFi connected!");
  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());

  // Initialize ThingSpeak
  ThingSpeak.begin(client);

  // Initialize MAX30105 sensor
  Serial.println("Initializing MAX30105...");
  if (!particleSensor.begin(Wire, I2C_SPEED_FAST)) {
    Serial.println("MAX30105 not found. Check wiring.");
    while (1);
  }

  particleSensor.setup();
  particleSensor.setPulseAmplitudeRed(0x1F);
  particleSensor.setPulseAmplitudeIR(0x1F);

  Serial.println("Place your finger on the sensor.");
  Serial.println("System ready!");
  
  // Show ready message on display
  display.clearDisplay();
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println(F("System Ready!"));
  display.println(F("Place finger on"));
  display.println(F("sensor to start"));
  display.display();
}

void loop() {
  // Collect sensor data
  collectSensorData();
  
  // Read temperature
  tempC = particleSensor.readTemperature();
  tempF = (tempC * 1.8) + 32.0;

  // Print to Serial
  Serial.print("Heart Rate: ");
  Serial.print(validHeartRate ? String(heartRate) + " bpm" : "Invalid");

  Serial.print(", SpO2: ");
  Serial.print(validSPO2 ? String(spo2) + " %" : "Invalid");

  Serial.print(", Temp: ");
  Serial.print(tempF);
  Serial.println(" °F");

  // Update display every second
  if (millis() - lastDisplayUpdate >= DISPLAY_UPDATE_INTERVAL) {
    updateDisplay();
    lastDisplayUpdate = millis();
  }

  // Upload to ThingSpeak every 15 seconds
  if (millis() - lastThingSpeakUpload >= UPLOAD_INTERVAL) {
    uploadToThingSpeak();
    lastThingSpeakUpload = millis();
  }

  delay(1000);  // Delay between readings
}

void collectSensorData() {
  // Collect data for SpO2 and Heart Rate calculation
  for (int i = 0; i < bufferLength; i++) {
    while (!particleSensor.available()) {
      particleSensor.check();
    }
    redBuffer[i] = particleSensor.getRed();
    irBuffer[i] = particleSensor.getIR();
    particleSensor.nextSample();
  }

  // Calculate SpO2 and Heart Rate
  maxim_heart_rate_and_oxygen_saturation(
    irBuffer, bufferLength, redBuffer,
    &spo2, &validSPO2,
    &heartRate, &validHeartRate
  );
}

void uploadToThingSpeak() {
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("=== Uploading to ThingSpeak ===");
    
    // Set field values
    if (validHeartRate) {
      ThingSpeak.setField(1, heartRate);
      Serial.print("Heart Rate: ");
      Serial.print(heartRate);
      Serial.println(" bpm");
    } else {
      ThingSpeak.setField(1, 0);
      Serial.println("Heart Rate: Invalid");
    }
    
    if (validSPO2) {
      ThingSpeak.setField(2, spo2);
      Serial.print("SpO2: ");
      Serial.print(spo2);
      Serial.println(" %");
    } else {
      ThingSpeak.setField(2, 0);
      Serial.println("SpO2: Invalid");
    }
    
    ThingSpeak.setField(3, tempF);
    Serial.print("Temperature: ");
    Serial.print(tempF);
    Serial.println(" °F");
    
    // Upload to ThingSpeak
    int httpCode = ThingSpeak.writeFields(myChannelNumber, myWriteAPIKey);
    
    if (httpCode == 200) {
      Serial.println("✓ Data uploaded successfully to ThingSpeak!");
    } else {
      Serial.print("✗ Error uploading to ThingSpeak. HTTP code: ");
      Serial.println(httpCode);
    }
    
    Serial.println("==============================");
  } else {
    Serial.println("WiFi not connected. Cannot upload to ThingSpeak.");
  }
}

void updateDisplay() {
  if (!displayInitialized) return;
  
  display.clearDisplay();
  
  // Header
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(F("MAX30105 Monitor"));
  
  // Draw separator line
  display.drawLine(0, 10, 128, 10, SSD1306_WHITE);
  
  // Heart Rate
  display.setCursor(0, 15);
  display.print(F("HR: "));
  if (validHeartRate) {
    display.print(heartRate);
    display.print(F(" bpm"));
  } else {
    display.print(F("Invalid"));
  }
  
  // SpO2
  display.setCursor(0, 25);
  display.print(F("SpO2: "));
  if (validSPO2) {
    display.print(spo2);
    display.print(F("%"));
  } else {
    display.print(F("Invalid"));
  }
  
  // Temperature
  display.setCursor(0, 35);
  display.print(F("Temp: "));
  display.print(tempF, 1);
  display.print(F(" F"));
  
  // WiFi Status
  display.setCursor(0, 45);
  display.print(F("WiFi: "));
  if (WiFi.status() == WL_CONNECTED) {
    display.print(F("Connected"));
  } else {
    display.print(F("Disconnected"));
  }
  
  // ThingSpeak Status
  display.setCursor(0, 55);
  display.print(F("TS: "));
  if (millis() - lastThingSpeakUpload < 20000) { // Uploaded within last 20 seconds
    display.print(F("Synced"));
  } else {
    display.print(F("Pending"));
  }
  
  display.display();
}

void showWelcomeScreen() {
  display.clearDisplay();
  display.setTextSize(2);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(10, 20);
  display.println(F("MAX30105"));
  display.setTextSize(1);
  display.setCursor(20, 40);
  display.println(F("Sensor Monitor"));
  display.display();
  delay(2000);
}

void showErrorScreen(String error) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 20);
  display.println(F("ERROR:"));
  display.setCursor(0, 35);
  display.println(error);
  display.display();
}

void printSensorStatus() {
  Serial.println("=== Sensor Status ===");
  Serial.print("Heart Rate: ");
  Serial.print(validHeartRate ? String(heartRate) + " bpm" : "Invalid");
  Serial.print(" | SpO2: ");
  Serial.print(validSPO2 ? String(spo2) + " %" : "Invalid");
  Serial.print(" | Temperature: ");
  Serial.print(tempF);
  Serial.println(" °F");
  Serial.println("====================");
}
