/**
 * AI-Driven Non-Invasive Multi-Sensor Pancreatic Cancer Risk Screening System
 * ESP32 Firmware
 * 
 * Hardware Wiring Connections:
 * Sensor       | ESP32 Pin (ADC1 Only!) | Notes
 * -------------|------------------------|---------------------------------------
 * MQ135 VOC    | GPIO 34                | Requires external 5V VCC, share GND
 * MQ3 Alcohol  | GPIO 35                | Requires external 5V VCC, share GND
 * MQ7 CO       | GPIO 32                | Requires external 5V VCC, share GND
 * Saliva pH    | GPIO 33                | Calibration via 4.01 and 7.00 buffers
 * Saliva EC    | GPIO 39                | Measures ionic conductance in mS/cm
 * 
 * CRITICAL DESIGN NOTE:
 * ESP32 ADC2 pins are disabled when WiFi is enabled. 
 * Therefore, we MUST use ADC1 pins: GPIO 32, 33, 34, 35, 36, 39.
 */

#include <WiFi.h>
#include <HTTPClient.h>

// WiFi Credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// Server API Endpoint
// Replace with the IP address of your Flask server (e.g., http://192.168.1.100:5000/api/telemetry)
const char* serverEndpoint = "http://192.168.1.10:5000/api/telemetry";

// Core Configurations
const int USER_ID = 1;               // Map to target patient profile
const int SAMPLING_INTERVAL_MS = 5000; // Ingestion rate
const int ADC_RESOLUTION = 4095;     // 12-bit ADC on ESP32
const float ESP32_VCC = 3.3;         // Operating reference voltage

// Sensor Pin Declarations (ADC1 Channels)
const int PIN_MQ135 = 34;
const int PIN_MQ3 = 35;
const int PIN_MQ7 = 32;
const int PIN_PH = 33;
const int PIN_EC = 39;

// MQ Sensors Calibration Parameters
// In a production build, these are calculated by running calibration in clean air.
float mq135_R0 = 10.0; // Calibration factor for MQ135 (Kohms)
float mq3_R0 = 10.0;   // Calibration factor for MQ3 (Kohms)
float mq7_R0 = 10.0;   // Calibration factor for MQ7 (Kohms)

// pH Sensor Parameters
float ph_calibration_offset = 0.00; // Calculated during buffer calibration

// Read Analog average helper (reduces high frequency ADC noise)
float readAnalogAverage(int pin, int samples = 20) {
  long sum = 0;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(pin);
    delay(5);
  }
  return (float)sum / samples;
}

// Convert MQ Sensor Analog reading to PPM estimate
float calculateMQ_PPM(float raw_adc, float R0, float rl_val = 1.0, float clean_air_ratio = 3.6) {
  float voltage = (raw_adc / ADC_RESOLUTION) * ESP32_VCC;
  if (voltage >= ESP32_VCC) voltage = ESP32_VCC - 0.01; // Avoid division by zero
  
  // Calculate sensor resistance RS
  float rs_gas = ((ESP32_VCC - voltage) * rl_val) / voltage;
  
  // Basic PPM approximation mapping: PPM = a * (RS/R0)^b
  // Values approximated from typical MQ datasheets
  float ratio = rs_gas / R0;
  float ppm = 116.6 * pow(ratio, -2.76); // General VOC curve base
  return max(0.0f, ppm);
}

// Convert pH sensor reading to pH units
float calculateSalivaPH(float raw_adc) {
  float voltage = (raw_adc / ADC_RESOLUTION) * ESP32_VCC;
  // Linear scale mapping for typical 0-3V pH probes
  // Midpoint (7.0 pH) typically reads ~1.5V on calibrated modules
  float pH = 7.0 + ((1.65 - voltage) / 0.18) + ph_calibration_offset;
  return max(0.0f, min(14.0f, pH));
}

// Convert EC sensor reading to mS/cm units
float calculateSalivaEC(float raw_adc) {
  float voltage = (raw_adc / ADC_RESOLUTION) * ESP32_VCC;
  // Conductivity mapping based on typical probe characteristics
  // Conductivity EC (mS/cm) = standard voltage coefficient
  float ec = (voltage * 2.5); // Example calibration scaling
  return max(0.0f, ec);
}

void connectToWiFi() {
  Serial.print("Connecting to WiFi network: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(1000);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Connected successfully!");
    Serial.print("ESP32 IP Address: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\nWiFi connection failed! Continuing offline mode...");
  }
}

void setup() {
  Serial.begin(115200);
  
  // Configure input resolution
  analogReadResolution(12); // 0 to 4095 range
  
  // Initialize Pins
  pinMode(PIN_MQ135, INPUT);
  pinMode(PIN_MQ3, INPUT);
  pinMode(PIN_MQ7, INPUT);
  pinMode(PIN_PH, INPUT);
  pinMode(PIN_EC, INPUT);
  
  connectToWiFi();
  Serial.println("ESP32 Initialized. Starting screening sensor collection loop...");
}

void loop() {
  // 1. Gather filtered readings
  float raw_mq135 = readAnalogAverage(PIN_MQ135);
  float raw_mq3   = readAnalogAverage(PIN_MQ3);
  float raw_mq7   = readAnalogAverage(PIN_MQ7);
  float raw_ph    = readAnalogAverage(PIN_PH);
  float raw_ec    = readAnalogAverage(PIN_EC);
  
  // 2. Perform sensor calibrations and conversions
  float mq135_ppm = calculateMQ_PPM(raw_mq135, mq135_R0);
  float mq3_ppm   = calculateMQ_PPM(raw_mq3, mq3_R0);
  float mq7_ppm   = calculateMQ_PPM(raw_mq7, mq7_R0);
  float saliva_ph = calculateSalivaPH(raw_ph);
  float saliva_ec = calculateSalivaEC(raw_ec);
  
  // Print values locally to serial console
  Serial.println("\n--- Telemetry Metrics ---");
  Serial.printf("MQ135 (VOC): %.2f PPM\n", mq135_ppm);
  Serial.printf("MQ3 (Alcohol): %.2f PPM\n", mq3_ppm);
  Serial.printf("MQ7 (CO): %.2f PPM\n", mq7_ppm);
  Serial.printf("Saliva pH: %.2f pH\n", saliva_ph);
  Serial.printf("Saliva EC: %.2f mS/cm\n", saliva_ec);
  
  // 3. Send data to cloud API if WiFi is active
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(serverEndpoint);
    http.addHeader("Content-Type", "application/json");
    
    // Construct JSON payload without needing external libraries
    String payload = "{";
    payload += "\"user_id\":" + String(USER_ID) + ",";
    payload += "\"mq135_ppm\":" + String(mq135_ppm, 2) + ",";
    payload += "\"mq3_ppm\":" + String(mq3_ppm, 2) + ",";
    payload += "\"mq7_ppm\":" + String(mq7_ppm, 2) + ",";
    payload += "\"saliva_ph\":" + String(saliva_ph, 2) + ",";
    payload += "\"saliva_ec\":" + String(saliva_ec, 2);
    payload += "}";
    
    Serial.println("Transmitting payload to API endpoint...");
    int httpResponseCode = http.POST(payload);
    
    if (httpResponseCode > 0) {
      String response = http.getString();
      Serial.print("Server HTTP Code: ");
      Serial.println(httpResponseCode);
      Serial.print("Response: ");
      Serial.println(response);
    } else {
      Serial.print("HTTP Error code: ");
      Serial.println(httpResponseCode);
    }
    http.end();
  } else {
    Serial.println("System offline: WiFi connection unavailable. Telemetry outputted to Serial only.");
    // Reconnect check
    if (millis() % 60000 < 5000) {
      connectToWiFi();
    }
  }
  
  delay(SAMPLING_INTERVAL_MS);
}
