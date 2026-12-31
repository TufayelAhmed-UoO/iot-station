# test_logic.py - tests for the decision logic. Run it on the LAPTOP; the Pico is not needed.
# Thonny on the laptop: open this file with logic.py and config.py in the same folder, press F5.
import config
import logic

OK, WARNING, ALARM = logic.OK, logic.WARNING, logic.ALARM
passed = 0
failed = 0


def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print("PASS  " + name)
    else:
        failed += 1
        print("FAIL  " + name)


def states_for(samples):
    """Feed smoothed temperatures one by one; return the state after each sample."""
    sm = logic.StateMachine(config)
    return [sm.update(t) for t in samples]


# ---- configuration sanity ----
check("L01 thresholds in order: ALARM_LOW < WARN_LOW < WARN_HIGH < ALARM_HIGH",
      config.ALARM_LOW < config.WARN_LOW < config.WARN_HIGH < config.ALARM_HIGH)
check("L02 upload interval is at least 15 s (ThingSpeak free-account limit)", config.UPLOAD_MS >= 15000)
check("L03 sample interval is not longer than the upload interval", config.SAMPLE_MS <= config.UPLOAD_MS)
check("L04 debounce is at least 2 samples and hysteresis is positive",
      config.DEBOUNCE_SAMPLES >= 2 and config.HYSTERESIS > 0)

# ---- sensor range: Oulu January readings below 0 C must be kept ----
check("L05 -20 C (cold Oulu January night outdoors) is accepted", logic.temp_valid(-20.0, config))
check("L06 -40 C is accepted (lower operating limit)", logic.temp_valid(-40.0, config))
check("L07 -40.1 C is rejected", not logic.temp_valid(-40.1, config))
check("L08 85.1 C is rejected", not logic.temp_valid(85.1, config))
check("L09 a missing reading (None) is rejected", not logic.temp_valid(None, config))
check("L10 1013 hPa is accepted and 1150 hPa is rejected",
      logic.press_valid(1013.0, config) and not logic.press_valid(1150.0, config))

# ---- moving average ----
ma = logic.MovingAverage(5)
for x in [20, 20, 20, 20, 20]:
    avg = ma.add(x)
check("L11 average of five 20 values is 20", abs(avg - 20.0) < 1e-9)
check("L12 one 40 among four 20s gives 24", abs(ma.add(40) - 24.0) < 1e-9)

# ---- state logic (smoothed values fed directly, default thresholds) ----
check("L13 indoor heated room (21.5 C) stays OK", all(s == OK for s in states_for([21.5] * 10)))

seq = [21] * 3 + [15] * 5 + [9] * 5 + [12] * 5 + [18] * 5
st = states_for(seq)
check("L14a cooling: still OK after one sample at 15 C; WARNING after three", st[4] == OK and st[5] == WARNING)
check("L14b cooling: ALARM after three samples at 9 C", st[9] == WARNING and st[10] == ALARM)
check("L14c back to 12 C: ALARM held for two samples, WARNING after three", st[14] == ALARM and st[15] == WARNING)
check("L14d warming to 18 C: WARNING held for two samples, OK after three", st[19] == WARNING and st[20] == OK)

st = states_for([22] * 3 + [31] * 5 + [22] * 5)
check("L15 hot mug (31 C): ALARM after three samples", st[4] == OK and st[5] == ALARM)
check("L16 back to 22 C: OK after three samples", st[9] == ALARM and st[10] == OK)

check("L17 debounce: two warm samples, one dip, two warm samples -> stays OK",
      all(s == OK for s in states_for([25, 25, 24, 25, 25])))

st = states_for([25] * 3 + [24.5] * 5 + [23.5] * 3)
check("L18 warm hysteresis: 24.5 C keeps WARNING, 23.5 C gives OK",
      st[2] == WARNING and all(s == WARNING for s in st[3:8]) and st[9] == WARNING and st[10] == OK)

st = states_for([31] * 3 + [29.5] * 3 + [28.5] * 3)
check("L19 hot hysteresis: 29.5 C keeps ALARM, 28.5 C gives WARNING", st[5] == ALARM and st[8] == WARNING)

st = states_for([21] * 3 + [9] * 3)
check("L20 sudden cold (door left open): OK to ALARM after three samples", st[4] == OK and st[5] == ALARM)

# one odd sample passed through the moving average must not trigger a warning
ma = logic.MovingAverage(config.AVG_SAMPLES)
raw = [21, 21, 21, 21, 35, 21, 21, 21, 21]
sm = logic.StateMachine(config)
check("L21 one 35 C spike does not trigger WARNING", all(sm.update(ma.add(t)) == OK for t in raw))

# ---- LED patterns ----
check("L22 OK: heartbeat is on at 0 ms and off at 1000 ms",
      logic.led_on(OK, 0) and not logic.led_on(OK, 1000))
check("L23 WARNING: solid on", all(logic.led_on(WARNING, t) for t in (0, 123, 999)))
check("L24 ALARM: 2 Hz blink (4 LED changes in one second)",
      sum(1 for t in range(1000) if logic.led_on(ALARM, t) != logic.led_on(ALARM, t + 1)) == 4)
check("L25 FAULT: 5 Hz blink (on at 0 ms, off at 150 ms)",
      logic.led_on(logic.FAULT, 0) and not logic.led_on(logic.FAULT, 150))

print()
print("%d passed, %d failed" % (passed, failed))
