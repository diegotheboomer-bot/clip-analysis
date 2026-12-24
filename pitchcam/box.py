"""Heat, battery and safe switch-off of the camera. liveserver.py starts it.

The prototype's button is a plain on/off switch in the battery line: press it in and the camera starts, press it out and the power is gone.
So switch off on the phone page first; the ring goes dark when everything is saved. The rest of this file is for a camera with a
switch board (Pololu 2809) and a button that springs back. Turn it on in /etc/haukcam.json: {"button": "GPIO1_A7", "off": "GPIO3_B7"}.

    python3 box.py check      on the camera: shows which pins, battery meter and temperatures it can read
    python3 box.py light 5    blinks the button light for 5 seconds (only with the optional light wire)
    python3 box.py off        cuts the power (only the shutdown script uses this, after everything is saved)

Button   short press: the match starts. Hold 3 seconds and let go (5 while recording): stop, save, switch off.
         A short press during a match does nothing, so nobody can stop a match by accident.
Light    in the prototype the white ring is simply on while the camera has power, and dark when it is safe to unplug.
         With the optional light wire it is steady: ready, slow pulse: recording, fast: look at the phone page.

Pins are set through the kernel's own interface (/dev/gpiochip*), so no extra library is needed.
"""
import errno
import fcntl
import glob
import json
import os
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

# 40-pin header of the NanoPC-T6, checked in its circuit diagram. Change them in /etc/haukcam.json, for example {"light": "GPIO3_C2"}.
PINS = {"button": None,             # optional: GPIO1_A7 (pin 15). The button's normally closed contact holds it at ground, a press lets it go high.
                                    # Never set it without that wire: an open pin reads as pressed
        "off": None,                # optional: GPIO3_B7 (pin 12), to OFF on the switch board. Pulled low by the chip, so it never cuts the power by itself
        "light": None}              # optional: GPIO3_C2 (pin 11) to a ready-made transistor module for the 12 V light
METER = {"bus": 8, "address": 0x40}     # INA219 battery meter on header pins 3 and 5; optional
CONFIG = Path("/etc/haukcam.json")

HOLD, HOLD_REC, SHORT = 3.0, 5.0, 1.0   # seconds
STUCK = 15.0                            # longer than any person holds it: a loose wire. Ignored, and the phone page says so
HOT, TOO_HOT = 85, 95                   # chip, in °C: warn, then save and switch off. The chip itself gives up at about 115
LOW, EMPTY = 15, 5                      # battery, in %: warn, then save and switch off before the battery cuts the power itself
# Four Li-ion cells in a row while the camera runs: volts -> % left. General curve, not measured on our battery yet.
CURVE = [(12.0, 0), (12.8, 5), (13.4, 12), (14.0, 25), (14.4, 42), (14.8, 58), (15.3, 74), (15.8, 88), (16.4, 100)]


class Pin:
    """One pin of the header. Same numbers on every kernel since 5.10 (linux/gpio.h, version 2 of the interface)."""
    GET_LINE, GET, SET, INFO = 0xC250B407, 0xC010B40E, 0xC010B40F, 0x8044B401
    IN, OUT, PULL_UP = 4, 8, 256

    def __init__(self, name, out=False):
        bank, line = int(name[4]), "ABCD".index(name[6]) * 8 + int(name[7])
        chip = os.open(self._chip(bank), os.O_RDWR | os.O_CLOEXEC)
        try:
            ask = bytearray(592)
            struct.pack_into("<I", ask, 0, line)
            ask[256:263] = b"haukcam"
            struct.pack_into("<Q", ask, 288, self.OUT if out else self.IN | self.PULL_UP)
            struct.pack_into("<I", ask, 560, 1)
            fcntl.ioctl(chip, self.GET_LINE, ask)
            self.fd = struct.unpack_from("<i", ask, 588)[0]
        finally:
            os.close(chip)

    @staticmethod
    def _chip(bank):
        for path in sorted(glob.glob("/dev/gpiochip*")):
            fd = os.open(path, os.O_RDWR | os.O_CLOEXEC)
            try:
                info = bytearray(68)
                fcntl.ioctl(fd, Pin.INFO, info)
                if info[32:64].split(b"\0")[0].decode() == f"gpio{bank}":
                    return path
            finally:
                os.close(fd)
        raise FileNotFoundError(errno.ENOENT, f"no pin bank gpio{bank} on this computer")

    def read(self):
        v = bytearray(struct.pack("<QQ", 0, 1))
        fcntl.ioctl(self.fd, self.GET, v)
        return v[0] & 1

    def write(self, on):
        fcntl.ioctl(self.fd, self.SET, bytearray(struct.pack("<QQ", int(bool(on)), 1)))


def settings():
    try:
        return {**PINS, **json.loads(CONFIG.read_text())}
    except (OSError, ValueError):
        return dict(PINS)


def temperature():
    """Hottest sensor of the chip in °C, or None."""
    t = []
    for f in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            t.append(int(Path(f).read_text()) / 1000)
        except (OSError, ValueError):
            pass
    return max(t, default=None)


def volts(bus=METER["bus"], address=METER["address"]):
    """Battery voltage from the meter, or None when there is no meter."""
    try:
        fd = os.open(f"/dev/i2c-{bus}", os.O_RDWR | os.O_CLOEXEC)
    except OSError:
        return None
    try:
        fcntl.ioctl(fd, 0x0703, address)
        os.write(fd, b"\x02")
        hi, lo = os.read(fd, 2)
        v = ((hi << 8 | lo) >> 3) * .004
        return v if 8 < v < 18 else None
    except OSError:
        return None
    finally:
        os.close(fd)


def percent(v):
    if v is None:
        return None
    if v <= CURVE[0][0]:
        return 0
    for (a, p), (b, q) in zip(CURVE, CURVE[1:]):
        if v <= b:
            return round(p + (q - p) * (v - a) / (b - a))
    return 100


def light_on(state, t):
    """Is the light on at second t? One pattern for each state."""
    if state == "ready":
        return True
    if state == "recording":
        return t % 2.4 < 1.5
    if state == "problem":
        return t % .4 < .2
    if state == "starting":
        return t % 1.2 < .25
    return False


class Box(threading.Thread):
    """match needs: on (recording), start(), stop(), saving, trouble() -> text or "". Everything else is optional hardware."""

    def __init__(self, match, button=None, light=None, volts=volts, temperature=temperature, power_off=None, clock=time.monotonic):
        super().__init__(daemon=True)
        self.match, self.button, self.light, self.clock = match, button, light, clock
        self.read_volts, self.read_heat, self.power_off = volts, temperature, power_off or switch_off
        self.down, self.flash, self.leaving, self.note, self.v, self.heat, self.checked = None, 0.0, False, "", None, None, -99.0
        self.hits, self.lit = 0, None

    @classmethod
    def for_camera(cls, match):
        """Opens the pins this computer has. Missing ones are left out: the camera must record without them too."""
        s, pins = settings(), {}
        for name, out in (("button", False), ("light", True)):
            try:
                pins[name] = Pin(s[name], out) if s.get(name) else None
            except OSError as e:
                print(f"{name}: not available ({e.strerror or e})", flush=True)
        return cls(match, **pins)

    @property
    def battery(self):
        return percent(self.v)

    @property
    def stuck(self):
        return self.down is not None and self.clock() - self.down > STUCK

    def leave(self, why=""):
        """Stop, save, switch off."""
        if not self.leaving:
            self.leaving, self.note = True, why
            threading.Thread(target=self._leave, daemon=True).start()

    def _leave(self):
        self.match.stop()
        end = time.time() + 90
        while self.match.saving and time.time() < end:
            time.sleep(.2)
        self.power_off()

    def step(self):
        """Called about 50 times a second."""
        t = self.clock()
        if self.button:
            pressed = self.button.read() == 1
            if pressed and self.down is None:
                self.down = t
            elif not pressed and self.down is not None:     # act when it is let go: a loose wire never lets go
                held, self.down = t - self.down, None
                if self.leaving or held < .04 or held > STUCK:
                    pass
                elif held >= (HOLD_REC if self.match.on else HOLD):
                    self.leave("Switched off with the button")
                elif held < SHORT:
                    self.flash = t
                    if not self.match.on and not self.match.saving:
                        ok, text = self.match.start()
                        self.note = "" if ok else text
        if t - self.checked >= 5:
            self.checked = t
            self._guard()
        if self.light:
            state = "off" if self.leaving else "recording" if self.match.on else "ready"
            if not self.leaving and self.match.trouble():
                state = "problem"
            on = light_on(state, t)
            if t - self.flash < .6 and self.flash:  # two quick flashes: "I felt that"
                on = int((t - self.flash) / .15) % 2 == 1
            if self.down is not None and SHORT < t - self.down < STUCK and not self.leaving:
                on = False                          # dark while you hold it: keep holding
            if on != self.lit:
                self.light.write(on)
                self.lit = on

    def _guard(self):
        self.heat, v = self.read_heat(), self.read_volts()
        self.v = v if v is None or self.v is None else self.v * .7 + v * .3     # a short dip is not an empty battery
        hot, empty = self.heat is not None and self.heat >= TOO_HOT, self.battery is not None and self.battery <= EMPTY
        self.hits = self.hits + 1 if hot or empty else 0
        if self.hits >= 3:                          # 3 times in a row, 5 seconds apart
            self.leave("Too hot" if hot else "Battery empty")

    def run(self):
        while True:
            try:
                self.step()
            except OSError as e:                    # a loose wire must never stop the recording
                print("button or light:", e, flush=True)
                time.sleep(2)
            time.sleep(.02)


def switch_off():
    """Shuts Linux down. When everything is on disk, the script that setup_live.sh installs calls `box.py off`, which cuts the power."""
    subprocess.run(["sudo", "-n", "systemctl", "poweroff"], check=False)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    s = settings()
    if cmd in ("off", "light") and not s[cmd]:
        print(f"{cmd}: no wire set in {CONFIG}")
    elif cmd == "off":
        p = Pin(s["off"], out=True)
        p.write(1)
        time.sleep(.5)
    elif cmd == "light":
        p, end = Pin(s["light"], out=True), time.time() + float(sys.argv[2] if len(sys.argv) > 2 else 5)
        while time.time() < end:
            p.write(light_on("problem", time.time()))
            time.sleep(.02)
    else:
        for name, what in (("button", "press it while this runs to see 1"), ("light", ""), ("off", "not touched here")):
            if not s[name]:
                print(f"{name:8}not used")
                continue
            try:
                print(f"{name:8}{s[name]}  found" + (f", reads {Pin(s[name]).read()}. {what}" if name == "button" else f"  {what}"))
                if name != "button":
                    Pin._chip(int(s[name][4]))
            except (OSError, TypeError) as e:
                print(f"{name:8}{s[name]}  NOT available: {e}")
        v = volts()
        print("battery ", f"{v:.2f} V, about {percent(v)} %" if v else "no meter found")
        print("heat    ", f"{temperature():.0f} °C" if temperature() else "no sensor found")


if __name__ == "__main__":
    main()
