# IoT Station: Temperature and Pressure Monitor

A Raspberry Pi Pico W reads temperature and pressure from a BMP280 sensor every 3 seconds. The on-board LED shows the temperature state (OK, WARNING, ALARM or FAULT), and the readings are uploaded to ThingSpeak over HTTPS. A web page shows the live data.

University of Oulu, Internet of Things course project, Group 18.

- Live dashboard: https://tufayelahmed-uoo.github.io/iot-station/
- ThingSpeak channel (public): https://thingspeak.com/channels/3629720

## Hardware

- Raspberry Pi Pico W, running MicroPython v1.29.0
- BMP280 sensor breakout, I2C address 0x76
- Jumper wires and a USB cable

| BMP280 | Pico W |
|---|---|
| VCC | 3V3 OUT (pin 36) |
| GND | GND (pin 38) |
| SCL | GP1 (pin 2) |
| SDA | GP0 (pin 1) |
| CSB | 3V3 OUT (pin 36) |
| SDO | GND |

CSB high selects I2C mode, and SDO to GND sets the address to 0x76. Unplug the USB cable before you change any wire.

## Files

| File | Purpose |
|---|---|
| `main.py` | Main program. Starts when the Pico W gets power. |
| `bmp280.py` | Sensor driver (I2C). |
| `logic.py` | Averaging, thresholds, hysteresis, debounce and LED patterns. No hardware code. |
| `test_logic.py` | Tests for `logic.py`. Run on a laptop. |
| `config.py` | Configuration for the project using `config.py`. Placeholders only. |
| `index.html` | Live dashboard page, served by GitHub Pages. |
| `evaluation/` | Logs of the five evaluation runs and `evaluate.py`. |

## Setup

1. Wire the sensor as shown above.
2. Copy `config.py` to `config.py`. Fill in your Wi-Fi name, Wi-Fi password, and ThingSpeak Write key. Thresholds and upload settings are also in this file.
3. In Thonny, copy `bmp280.py`, `logic.py`, `config.py` and `main.py` to the root of the Pico W.
4. Unplug and reconnect the Pico W. `main.py` starts by itself. The Shell shows the temperature, the state, and each upload reply.

Each run writes `log_<RUN_LABEL>.csv` on the Pico W. Use a new `RUN_LABEL` for each run, because a repeated label adds rows to the old file.

## States

| State | Condition | LED |
|---|---|---|
| OK | 16 °C < T < 25 °C | Short flash every 2 s |
| WARNING | T ≤ 16 °C or T ≥ 25 °C | Solid |
| ALARM | T ≤ 10 °C or T ≥ 30 °C | Blinks at 2 Hz |
| FAULT | 3 invalid sensor readings in a row | Blinks at 5 Hz |

T is the 5-sample moving average of the temperature. A state change needs 3 samples in a row. Leaving WARNING or ALARM needs the temperature to move 1 °C back inside the limit. Pressure is logged and uploaded, but it does not change the state.

## ThingSpeak fields

| Field | Content |
|---|---|
| field1 | Raw temperature (°C) |
| field2 | Pressure (hPa) |
| field3 | Average temperature (°C) |
| field4 | State: 0 OK, 1 WARNING, 2 ALARM, 3 FAULT |
| field5 | Upload number in the current run |

By default the Pico W uploads every 16 seconds. Free ThingSpeak accepts one update every 15 seconds.

## Tests and evaluation

- Tests: run `python test_logic.py` on a laptop. The expected result is `28 passed, 0 failed`. No hardware is needed.
- Evaluation: run `python evaluate.py` inside the `evaluation/` folder. It prints one row per run and writes `evaluation_summary.csv`.

## Security

- The Wi-Fi password and the ThingSpeak Write key are kept only in `config.py`. That file is listed in `.gitignore` and is not in this repository.
- Uploads use HTTPS. The code does not check the server certificate, and the Write key is part of the upload URL. Keep `ALLOW_HTTP_FALLBACK = False`.

The full project report is submitted separately.
