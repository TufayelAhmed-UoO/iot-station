# bmp280.py - small BMP280 driver for MicroPython (temperature and pressure).
# Wiring used in this project:
#   VCC -> 3V3(OUT) pin 36   GND -> GND pin 38   SCL -> GP1 pin 2   SDA -> GP0 pin 1
#   CSB -> 3V3(OUT) pin 36 (selects I2C mode)    SDO -> GND pin 38 (I2C address 0x76)
import struct
import time

CHIP_IDS = (0x58, 0x60)  # 0x58 = BMP280 (the kit sensor), 0x60 = BME280 (same temperature/pressure maths)

_REG_CHIP_ID = 0xD0
_REG_RESET = 0xE0
_REG_CALIB = 0x88        # 24 bytes of calibration constants
_REG_CONFIG = 0xF5
_REG_CTRL_MEAS = 0xF4
_REG_DATA = 0xF7         # 6 bytes: pressure (3 bytes), then temperature (3 bytes)


class BMP280:
    def __init__(self, i2c, addr=0x76):
        self.i2c = i2c
        self.addr = addr
        chip_id = i2c.readfrom_mem(addr, _REG_CHIP_ID, 1)[0]
        if chip_id not in CHIP_IDS:
            raise RuntimeError("not a BMP280, chip id 0x%02X" % chip_id)
        i2c.writeto_mem(addr, _REG_RESET, b"\xB6")  # soft reset
        time.sleep_ms(10)
        c = i2c.readfrom_mem(addr, _REG_CALIB, 24)
        (self.T1, self.T2, self.T3,
         self.P1, self.P2, self.P3, self.P4, self.P5, self.P6,
         self.P7, self.P8, self.P9) = struct.unpack("<HhhHhhhhhhhh", c)
        i2c.writeto_mem(addr, _REG_CONFIG, b"\x08")     # filter x4, standby 0.5 ms (written while asleep)
        i2c.writeto_mem(addr, _REG_CTRL_MEAS, b"\x4F")  # temperature x2, pressure x4, normal mode
        time.sleep_ms(100)

    def read(self):
        """Return (temperature in degrees C, pressure in hPa). Pressure is None if the maths fails."""
        d = self.i2c.readfrom_mem(self.addr, _REG_DATA, 6)
        adc_p = (d[0] << 12) | (d[1] << 4) | (d[2] >> 4)
        adc_t = (d[3] << 12) | (d[4] << 4) | (d[5] >> 4)

        # temperature (floating-point formula from the Bosch datasheet)
        v1 = (adc_t / 16384.0 - self.T1 / 1024.0) * self.T2
        v2 = adc_t / 131072.0 - self.T1 / 8192.0
        v2 = v2 * v2 * self.T3
        t_fine = v1 + v2
        temp = t_fine / 5120.0

        # pressure (floating-point formula from the Bosch datasheet)
        q1 = t_fine / 2.0 - 64000.0
        q2 = q1 * q1 * self.P6 / 32768.0
        q2 = q2 + q1 * self.P5 * 2.0
        q2 = q2 / 4.0 + self.P4 * 65536.0
        q1 = (self.P3 * q1 * q1 / 524288.0 + self.P2 * q1) / 524288.0
        q1 = (1.0 + q1 / 32768.0) * self.P1
        if q1 == 0.0:
            return temp, None
        p = 1048576.0 - adc_p
        p = (p - q2 / 4096.0) * 6250.0 / q1
        q1 = self.P9 * p * p / 2147483648.0
        q2 = p * self.P8 / 32768.0
        p = p + (q1 + q2 + self.P7) / 16.0
        return temp, p / 100.0  # Pa -> hPa
