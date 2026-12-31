# logic.py - decision logic for the station. No hardware code here, so it also runs on the laptop.
OK = 0
WARNING = 1
ALARM = 2
FAULT = 3          # the sensor is not giving good readings
NAMES = ("OK", "WARNING", "ALARM", "FAULT")


def temp_valid(t, cfg):
    """True if a temperature is inside the BMP280 operating range (-40 to +85 C)."""
    return t is not None and cfg.TEMP_MIN_VALID <= t <= cfg.TEMP_MAX_VALID


def press_valid(p, cfg):
    """True if a pressure is inside the BMP280 operating range (300 to 1100 hPa)."""
    return p is not None and cfg.PRESS_MIN_VALID <= p <= cfg.PRESS_MAX_VALID


class MovingAverage:
    """Average of the last `size` values."""

    def __init__(self, size):
        self.size = size
        self.values = []

    def add(self, x):
        self.values.append(x)
        if len(self.values) > self.size:
            self.values.pop(0)
        return sum(self.values) / len(self.values)


def next_level(t, current, cfg):
    """Return the level that the smoothed temperature t supports, given the level we are in now.

    Hysteresis: once in WARNING or ALARM, the value must move HYSTERESIS degrees back
    inside before that level is left. This stops the LED flickering at a threshold.
    """
    h = cfg.HYSTERESIS
    # ALARM zone: too cold or too hot
    if t >= cfg.ALARM_HIGH or t <= cfg.ALARM_LOW:
        return ALARM
    if current == ALARM and (t <= cfg.ALARM_LOW + h or t >= cfg.ALARM_HIGH - h):
        return ALARM  # still inside the hysteresis band of the alarm
    # WARNING zone
    if t >= cfg.WARN_HIGH or t <= cfg.WARN_LOW:
        return WARNING
    if current in (WARNING, ALARM) and not (cfg.WARN_LOW + h < t < cfg.WARN_HIGH - h):
        return WARNING  # still inside the hysteresis band of the warning
    return OK


class StateMachine:
    """Keeps the committed state. A new state is taken only after DEBOUNCE_SAMPLES samples
    in a row point to it, so one odd value does not change the LED or the cloud state."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.state = OK
        self._wanted = None
        self._count = 0

    def update(self, smooth_t):
        wanted = next_level(smooth_t, self.state, self.cfg)
        if wanted == self.state:
            self._wanted = None
            self._count = 0
        elif wanted == self._wanted:
            self._count += 1
        else:
            self._wanted = wanted
            self._count = 1
        if self._wanted is not None and self._count >= self.cfg.DEBOUNCE_SAMPLES:
            self.state = self._wanted
            self._wanted = None
            self._count = 0
        return self.state


def led_on(state, now_ms):
    """LED on (True) or off (False) for a state at time now_ms. Call it often, e.g. every 10 ms."""
    if state == OK:
        return (now_ms % 2000) < 60     # short heartbeat every 2 s
    if state == WARNING:
        return True                     # solid
    if state == ALARM:
        return (now_ms % 500) < 250     # 2 Hz blink
    return (now_ms % 200) < 100         # FAULT: 5 Hz blink
