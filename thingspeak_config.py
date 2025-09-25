# ThingSpeak Configuration
# Replace these values with your actual ThingSpeak channel details

# Your ThingSpeak Channel ID
THINGSPEAK_CHANNEL_ID = "3090589"

# Your ThingSpeak Read API Key (for reading data)
THINGSPEAK_READ_API_KEY = "T186V6T62XO2ZET3"

# Field mappings for your ThingSpeak channel
# Update these based on your ESP32 code field assignments
FIELD_MAPPINGS = {
    'heart_rate': 1,    # Field 1: Heart Rate (BPM)
    'spo2': 2,         # Field 2: SpO2 (%)
    'temperature': 3   # Field 3: Temperature (°C)
}

# ThingSpeak API URLs
THINGSPEAK_BASE_URL = "https://api.thingspeak.com"
THINGSPEAK_CHANNELS_URL = f"{THINGSPEAK_BASE_URL}/channels"
THINGSPEAK_FEEDS_URL = f"{THINGSPEAK_BASE_URL}/channels/{THINGSPEAK_CHANNEL_ID}/feeds"

# Data refresh interval (seconds)
DATA_REFRESH_INTERVAL = 5

# Number of recent data points to fetch
RECENT_DATA_POINTS = 100
