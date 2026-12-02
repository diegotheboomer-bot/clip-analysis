"""One GPIO17 LED driven by recorder health."""
import json
import time
from urllib.request import urlopen


def apply(led, status):
    problem = (status.get("cameras",0)<2 or
               (status.get("temp") or 0)>=status.get("warn_temp",75) or
               max(status.get("dropped_pct",[0]) or [0])>5)
    if problem:
        led.blink(on_time=.15,off_time=.15)
    elif status.get("recording"):
        led.blink(on_time=.8,off_time=.8)
    else:
        led.on()


def main():
    from gpiozero import LED
    with LED(17) as led:
        while True:
            try:
                with urlopen("http://127.0.0.1:8080/api/status",timeout=3) as response:
                    apply(led,json.load(response))
            except Exception:
                led.blink(on_time=.15,off_time=.15)
            time.sleep(2)


if __name__=="__main__":
    main()
