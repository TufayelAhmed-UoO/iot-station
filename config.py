# config.py - the ONLY file you change for your Wi-Fi, your ThingSpeak key and the thresholds.
# SECRET: never upload the real values to GitHub. Commit a copy with placeholders instead.

# ---- Wi-Fi and ThingSpeak (secrets) ----
WIFI_ENABLED = True                      # False = sensor-only test (no Wi-Fi, no upload)
WIFI_SSID = "xxxxxxxxxx"          # must be a 2.4 GHz network with WPA2-Personal (eduroam does not work)
WIFI_PASSWORD = "xxxxxxxxxx"
TS_WRITE_KEY = "xxxxxxxxxx"

# ---- Timing ----
SAMPLE_MS = 3000          # read the sensor every 3 s
UPLOAD_MS = 16000         # upload every 16 s (ThingSpeak free account: at most one update per 15 s)
RUN_LABEL = "S3_r1"    # name of this run; the log is saved as log_<RUN_LABEL>.csv on the Pico
FIELDS_MODE = 1           # 5 = all five fields, 1 = only field1 (evaluation scenario B)

# ---- Temperature rules, degrees C ----
# A heated room in Oulu is about 20-22 C = OK. A cold room means heating failure or an open window.
WARN_LOW = 16.0           # colder than this = WARNING
ALARM_LOW = 10.0          # colder than this = ALARM (pipes and rooms at risk of freezing)
WARN_HIGH = 25.0          # warmer than this = WARNING
ALARM_HIGH = 30.0         # warmer than this = ALARM
HYSTERESIS = 1.0          # a level is left only after the value moves this far back inside
DEBOUNCE_SAMPLES = 3      # the new state must be seen in 3 samples in a row (about 9 s)
AVG_SAMPLES = 5           # moving average over 5 samples (about 15 s)

# ---- Valid sensor range: the BMP280 OPERATING range, not the 0..65 C accuracy band ----
# Oulu in January is often below 0 C. Those readings must be kept, not thrown away.
TEMP_MIN_VALID = -40.0
TEMP_MAX_VALID = 85.0
PRESS_MIN_VALID = 300.0
PRESS_MAX_VALID = 1100.0

# ---- Security options ----
USE_HTTPS = True               # send over HTTPS: the key is hidden on the Wi-Fi network
ALLOW_HTTP_FALLBACK = True     # if HTTPS fails, use HTTP. WARNING: the key is then sent in plain text
