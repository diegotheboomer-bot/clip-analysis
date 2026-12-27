"""Lists the files the iPhone app may fetch by itself. Run it after changing one of them, then publish pitchcam/web/app to the site."""
import hashlib, json, pathlib

A = pathlib.Path(__file__).resolve().parent.parent / "pitchcam/web/app"
files = [A / "shop/match11.json", A / "shop/last2.webp", A / "shop/cam3d.json"] + [A / f"thumbs/g{n}.jpg" for n in (2, 4, 5, 6)]
files += [p for p in sorted((A / "phone").iterdir()) if p.suffix in (".webp", ".json") and p.name != "online.json"]
json.loads((A / "phone/content.json").read_text())
out = {"format": 1, "files": {p.name: {"path": str(p.relative_to(A)), "sha": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}}
assert len(out["files"]) == len(files), "two files with the same name"
(A / "phone/online.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(files), "files")
