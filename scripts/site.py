"""Stage only public assets into a fresh directory for Pages or local review."""

import json
import shutil
import subprocess
from pathlib import Path

web = Path("web")
dest = Path("dist")
dest.mkdir(exist_ok=False)
files = [
    Path(x)
    for x in subprocess.check_output(["git", "ls-files", "web"], text=True).splitlines()
    if not x.startswith("web/data/")
]
data = web / "data"
files.extend(
    data / name
    for name in ("summary.json", "inventory.json", "shade.json", "context.geojson", "ward.geojson")
)
summary = json.loads((data / "summary.json").read_bytes())
for i, case in enumerate(summary["scenarios"]):
    stem = f"scenario-{i}"
    assert case["stem"] == stem
    files.extend(data / (stem + ext) for ext in (".json", ".geojson", ".csv", "-top50.csv"))
    for j in range((summary["buildings"] + 99) // 100):
        files.extend(data / f"{stem}-{lang}-{j}.json" for lang in ("english", "telugu"))
for source in files:
    target = dest / source.relative_to(web)
    target.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(source, target)
print(f"Staged {len(files)} public assets")
