"""Resumable match processing. Paths in the configuration are relative to the match."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from filelock import FileLock, Timeout

HERE = Path(__file__).resolve().parent


def steps(cfg):
    def script(name, *args):
        return [sys.executable, "-u", str(HERE / name), *map(str, args)]
    left, right = cfg["left"], cfg["right"]
    sidecars = [str(Path(p).with_name(Path(p).stem + "_pts.txt")) for p in (left, right)]
    yield ("stitch", [left, right], ["session.json", *sidecars],
           script("stitch.py", left, right, "-o", "pano.mp4", *cfg["stitch"]),
           ["pano.mp4", "pano.geometry.npz", "pano.background.jpg"])
    models = [cfg["player"]]
    args = ["pano.mp4", "--player", cfg["player"], "--every", cfg["every"]]
    outputs = ["pano.tracks.jsonl"]
    if cfg["ball"]:
        args += ["--ball", cfg["ball"]]
        models.append(cfg["ball"])
        outputs.append("pano.ball.json")
    yield "detect", models, [str(HERE / "byte_tracker.py")], script("infer.py", *args), outputs
    yield ("kits", [cfg["points"]], [], script("pitchmap.py", "kits", "pano.mp4", cfg["points"],
           "--groups", cfg["groups"]), ["pano.kits/groups.npz", "pano.kits/groups.json"])
    yield ("render", [cfg["kits"]], [], script("pitchmap.py", "render", "pano.mp4", cfg["points"],
           cfg["kits"]), ["pano.map.mp4", "pano.boxes.mp4", "pano.review.json", "pano.positions.csv", "pano.pitch.json"])
    from .stitch import probe
    fps = probe("pano.mp4")[2]
    dimensions = json.loads(Path("pano.pitch.json").read_text())
    yield ("heatmap", [], [], script("heatmap_data.py", "pano.positions.csv", "--fps", fps, "--length",
           cfg["pitch_length"] or dimensions["length"], "--width", cfg["pitch_width"] or dimensions["width"], "-o", "heatmap.json"), ["heatmap.json"])

    plugin_dir = Path(cfg["plugins"])
    for manifest in sorted(plugin_dir.glob("*/plugin.json")):
        spec = json.loads(manifest.read_text())
        model = manifest.parent / spec["model"]
        name = manifest.parent.name
        output = f"plugin-{name}.jsonl"
        yield (f"plugin/{name}", [str(manifest), str(model)], [],
               script("plugin_runner.py", "pano.mp4", manifest, output), [output])


def stamp(path):
    stat = Path(path).stat()
    return [stat.st_size, stat.st_mtime_ns]


def run(cfg, workflow=steps):
    state = Path(".hauk-progress.json")
    saved = json.loads(state.read_text()) if state.exists() else {}
    clean = True
    with Path("process.log").open("a", buffering=1) as log:
        def report(msg):
            print(msg, flush=True)
            print(msg, file=log)
        for name, required, optional, cmd, outputs in workflow(cfg):
            missing = [p for p in required if not Path(p).is_file()]
            if missing:
                message = f"{name} needs {', '.join(missing)}. Supply it and rerun."
                print(message, file=log)
                raise ValueError(message)
            inputs = {p: stamp(p) for p in [*required, *optional, cmd[2]] if Path(p).is_file()}
            signature = [cmd, inputs]
            entry = saved.get(name, {})
            if clean and entry.get("inputs") == signature and all(
                    Path(p).is_file() and entry["outputs"].get(p) == stamp(p) for p in outputs):
                report(f"Skip {name} (finished)")
                continue
            clean = False
            # Invalidate downstream receipts before any existing output can be overwritten.
            completed = list(saved)
            if name in completed:
                for key in completed[completed.index(name):]:
                    del saved[key]
            def checkpoint():
                tmp = state.with_suffix(".tmp")
                tmp.write_text(json.dumps(saved))
                tmp.replace(state)
            checkpoint()
            report(f"Run {name}")
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
                for line in proc.stdout:
                    report(line.rstrip())
                if proc.wait():
                    raise ValueError(f"{name} failed. See process.log")
            if not all(Path(p).is_file() and Path(p).stat().st_size for p in outputs):
                raise ValueError(f"{name} did not produce all expected files")
            saved[name] = {"inputs": signature, "outputs": {p: stamp(p) for p in outputs}}
            checkpoint()


def main():
    import os
    parser = argparse.ArgumentParser(prog="hauk")
    sub = parser.add_subparsers(dest="action", required=True)
    process = sub.add_parser("process")
    process.add_argument("match_folder", type=Path)
    process.add_argument("--config", type=Path)
    report = sub.add_parser("report")
    report.add_argument("match_folder",type=Path)
    evaluation = sub.add_parser("eval")
    evaluation.add_argument("match_folder",type=Path)
    for name in ("player-key","ball-key","id-key","points"):
        evaluation.add_argument("--"+name,type=Path)
    evaluation.add_argument("--min-frame",type=int,default=0)
    a = parser.parse_args()
    if a.action == "eval":
        from .evaluation import evaluate
        evaluate(a.match_folder,a.player_key,a.ball_key,a.id_key,a.points,a.min_frame)
        return
    if a.action == "report":
        from .report import write_report
        write_report(a.match_folder)
        return
    explicit = a.config.resolve() if a.config else None
    try:
        os.chdir(a.match_folder)
        defaults = json.loads((HERE / "process.json").read_text())
        config = explicit or Path("hauk.json")
        if explicit or config.exists():
            overrides = json.loads(config.read_text())
            if set(overrides) - defaults.keys():
                raise ValueError("Unknown options: " + str(set(overrides) - defaults.keys()))
            defaults.update(overrides)
        session = Path("session.json")
        if session.exists():
            details = json.loads(session.read_text()).get("match",{})
            defaults["pitch_length"] = details.get("length",defaults["pitch_length"])
            defaults["pitch_width"] = details.get("width",defaults["pitch_width"])
        with FileLock(".hauk-process.lock", timeout=0):
            run(defaults)
    except (OSError, ValueError, Timeout) as exc:
        parser.exit(1, f"{exc}\n")
