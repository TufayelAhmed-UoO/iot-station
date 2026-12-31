# main.py - temperature and pressure station on the Raspberry Pi Pico W (BMP280 sensor).
# Copy this file to the Pico with the name main.py. It starts by itself when the Pico gets power.
import gc
import time

import network
import urequests
from machine import I2C, Pin

import bmp280
import config
import logic

led = Pin("LED", Pin.OUT)
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)
wlan = network.WLAN(network.STA_IF)


def open_sensor():
    try:
        s = bmp280.BMP280(i2c)
        print("Sensor: BMP280 ready")
        return s
    except Exception as e:
        print("Sensor: not found -", e)
        return None


def wifi_connect(timeout_ms):
    if not config.WIFI_ENABLED:
        return False
    wlan.active(True)
    try:
        wlan.config(pm=0xA11140)  # Wi-Fi power saving off: fewer delays on the Pico W
    except Exception:
        pass
    if wlan.isconnected():
        return True
    print("Wi-Fi: connecting to", config.WIFI_SSID)
    wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
    start = time.ticks_ms()
    while not wlan.isconnected():
        if time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
            print("Wi-Fi: not connected, status =", wlan.status())
            return False
        time.sleep_ms(200)
    print("Wi-Fi: connected, IP =", wlan.ifconfig()[0])
    return True


def build_query(seq, temp_raw, press, temp_avg, state):
    if config.FIELDS_MODE == 1:
        return "field1={:.2f}".format(temp_raw)
    return "field1={:.2f}&field2={:.1f}&field3={:.2f}&field4={}&field5={}".format(
        temp_raw, press, temp_avg, state, seq)


def send_to_thingspeak(seq, temp_raw, press, temp_avg, state):
    """Return the ThingSpeak entry number (above 0 = accepted), 0 = rejected, -1 = no answer."""
    query = build_query(seq, temp_raw, press, temp_avg, state)
    urls = []
    if config.USE_HTTPS:
        urls.append("https://api.thingspeak.com/update?api_key=" + config.TS_WRITE_KEY + "&" + query)
    if (not config.USE_HTTPS) or config.ALLOW_HTTP_FALLBACK:
        urls.append("http://api.thingspeak.com/update?api_key=" + config.TS_WRITE_KEY + "&" + query)
    for url in urls:
        gc.collect()  # free memory before each network request
        try:
            r = urequests.get(url)
            body = r.text
            r.close()
            return int(body.strip())
        except Exception as e:
            # never print the url here: it contains the key
            print("Upload failed over", url[:5], "-", e)
    return -1


def log_row(path, text):
    try:
        f = open(path, "a")
        f.write(text + "\n")
        f.close()
    except OSError as e:
        print("Log error:", e)


def two_decimals(x):
    return "" if x is None else "%.2f" % x


def main():
    print("=== station start, run:", config.RUN_LABEL, "===")
    log_path = "log_" + config.RUN_LABEL + ".csv"
    log_row(log_path, "ms,kind,seq,temp_raw,temp_avg,press_hpa,state,reply,req_ms")

    sensor = open_sensor()
    wifi_connect(20000)

    avg = logic.MovingAverage(config.AVG_SAMPLES)
    sm = logic.StateMachine(config)
    state = logic.OK
    prev_state = logic.OK
    fault_count = 0
    temp_raw = None
    press = None
    temp_avg = None
    seq = 0
    accepted = 0
    attempts = 0

    t0 = time.ticks_ms()
    next_sample = t0
    next_upload = time.ticks_add(t0, config.UPLOAD_MS)

    while True:
        now = time.ticks_ms()
        elapsed = time.ticks_diff(now, t0)

        # 1) read the sensor every SAMPLE_MS
        if time.ticks_diff(now, next_sample) >= 0:
            next_sample = time.ticks_add(next_sample, config.SAMPLE_MS)
            if sensor is None:
                sensor = open_sensor()
            t_new = None
            p_new = None
            if sensor is not None:
                try:
                    t_new, p_new = sensor.read()
                except OSError as e:
                    print("Sensor read error:", e)
                    sensor = None  # the next sample tries to open the sensor again
            if logic.temp_valid(t_new, config) and logic.press_valid(p_new, config):
                fault_count = 0
                temp_raw = t_new
                press = p_new
                temp_avg = avg.add(t_new)
                sm.update(temp_avg)
                print("{:8d} ms  t={:6.2f} C  avg={:6.2f} C  p={:7.1f} hPa  state={}".format(
                    elapsed, temp_raw, temp_avg, press, logic.NAMES[sm.state]))
            else:
                fault_count += 1
                print("{:8d} ms  bad reading, {} in a row".format(elapsed, fault_count))
            state = logic.FAULT if fault_count >= 3 else sm.state
            if state != prev_state:
                print(">>> state changed to", logic.NAMES[state])
                log_row(log_path, "{},S,{},{},{},{},{},,".format(
                    elapsed, seq, two_decimals(temp_raw), two_decimals(temp_avg),
                    two_decimals(press), state))
                prev_state = state

        # 2) LED: the pattern for the current state (the timing is inside led_on)
        led.value(1 if logic.led_on(state, now) else 0)

        # 3) upload to ThingSpeak every UPLOAD_MS, once a good reading exists
        if time.ticks_diff(now, next_upload) >= 0:
            next_upload = time.ticks_add(next_upload, config.UPLOAD_MS)
            if temp_raw is not None:
                seq += 1
                reply = -2   # -2 = skipped, no Wi-Fi
                req_ms = 0   # how long the ThingSpeak request took (for the evaluation)
                if config.WIFI_ENABLED:
                    if not wlan.isconnected():
                        print("Wi-Fi lost, trying to reconnect")
                        wifi_connect(10000)
                    if wlan.isconnected():
                        attempts += 1
                        req_start = time.ticks_ms()
                        reply = send_to_thingspeak(seq, temp_raw, press, temp_avg, state)
                        req_ms = time.ticks_diff(time.ticks_ms(), req_start)
                        if reply > 0:
                            accepted += 1
                print("upload seq={} reply={} accepted={}/{} req_ms={}".format(
                    seq, reply, accepted, attempts, req_ms))
                log_row(log_path, "{},U,{},{},{},{},{},{},{}".format(
                    time.ticks_diff(time.ticks_ms(), t0), seq, two_decimals(temp_raw),
                    two_decimals(temp_avg), two_decimals(press), state, reply, req_ms))

        time.sleep_ms(10)


main()
