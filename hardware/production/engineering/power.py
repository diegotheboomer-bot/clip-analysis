"""HAUK first-pass energy and heat budgets. Inputs are examples, not measurements."""
import argparse
import json
from dataclasses import asdict, dataclass
from math import isfinite


@dataclass(frozen=True)
class Inputs:
    cell_v: float = 3.6        # 4S1P nominal cell voltage
    cell_ah: float = 5.0
    retained: float = 0.80     # accessible fraction after aging, cutoff and conditions
    reserve: float = 0.15      # fraction of accessible energy held back
    efficiency: float = 0.90   # pack terminals to regulated rails
    hours: float = 2.5
    rails_w: float = 20.0      # entire downstream load, including the SoC
    soc_w: float = 8.0
    ambient_c: float = 35.0
    die_target_c: float = 80.0
    die_plate_k_w: float = 2.0
    sun_w_m2: float = 800.0
    projected_m2: float = 0.020
    absorptance: float = 0.20
    internal_loss_w: float = 1.0   # battery heat upstream of pack terminals


def budget(p: Inputs) -> dict:
    if not all(map(isfinite, asdict(p).values())):
        raise ValueError("Inputs must be finite")
    if min(p.cell_v, p.cell_ah, p.hours, p.rails_w) <= 0:
        raise ValueError("Energy, duration and rail load must be positive")
    if not (0 < p.retained <= 1 and 0 < p.efficiency <= 1
            and 0 <= p.reserve < 1 and 0 <= p.absorptance <= 1):
        raise ValueError("Invalid fraction")
    if not (0 <= p.soc_w <= p.rails_w) or min(
        p.die_plate_k_w, p.sun_w_m2, p.projected_m2, p.internal_loss_w
    ) < 0:
        raise ValueError("Invalid load, resistance or solar input")

    nominal = 4 * p.cell_v * p.cell_ah
    rail_wh = nominal * p.retained * (1 - p.reserve) * p.efficiency
    pack_w = p.rails_w / p.efficiency
    sun = p.absorptance * p.projected_m2 * p.sun_w_m2
    rejected_w = pack_w + p.internal_loss_w + sun
    plate_limit = p.die_target_c - p.soc_w * p.die_plate_k_w
    rise = plate_limit - p.ambient_c
    return {
        "nominal_wh": nominal,
        "usable_rail_wh": rail_wh,
        "pack_terminal_w": pack_w,
        "hours_to_reserve": rail_wh / p.rails_w,
        "max_average_rails_w": rail_wh / p.hours,
        "min_nominal_pack_wh": nominal * p.rails_w * p.hours / rail_wh,
        "absorbed_sun_w": sun,
        "heat_to_reject_w": rejected_w,
        "die_limited_plate_c": plate_limit,
        # No positive passive resistance can meet a nonpositive temperature rise.
        "max_plate_ambient_k_w": rise / rejected_w if rise > 0 else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name, value in asdict(Inputs()).items():
        parser.add_argument("--" + name.replace("_", "-"), type=float, default=value)
    inputs = Inputs(**vars(parser.parse_args()))
    try:
        results = budget(inputs)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"assumed_inputs": asdict(inputs), "results": results}, indent=2))
