"""Build a ward inventory and a standalone, north-up preview from pinned inputs."""

import argparse
import hashlib
import json
import math
import shutil
import tempfile
import tomllib
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[2]


def cached(path, url, digest):
    def verify(file):
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Checksum mismatch for {file}")

    if path.exists():
        verify(path)
    else:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            pending = Path(temp.name)
        try:
            with urllib.request.urlopen(url, timeout=120) as response, pending.open("wb") as out:
                shutil.copyfileobj(response, out)
            verify(pending)
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)
    return path


def tile_bounds(key):
    x = y = 0
    for digit in map(int, key):
        x = 2 * x + (digit & 1)
        y = 2 * y + (digit >> 1)
    n = 2 ** len(key)

    def latitude(row):
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * row / n))))

    return box(x / n * 360 - 180, latitude(y + 1), (x + 1) / n * 360 - 180, latitude(y))


def polygonal(geom):
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    if geom.geom_type == "GeometryCollection":
        return shapely.union_all([polygonal(part) for part in geom.geoms])
    return Polygon()


def clean(frame, boundary, settings):
    counts = Counter(dict.fromkeys(
        ("bbox_candidates", "invalid_repaired", "empty_after_repair", "outside_or_touching",
         "clipped", "slivers_removed", "duplicates_removed", "retained"), 0
    ))
    rows = []
    counts["bbox_candidates"] = len(frame)
    for fid, geom in frame.geometry.items():
        if geom is not None and not geom.is_valid:
            geom = shapely.make_valid(geom)
            counts["invalid_repaired"] += 1
        geom = polygonal(geom) if geom is not None else Polygon()
        if geom.is_empty:
            counts["empty_after_repair"] += 1
            continue
        clipped = polygonal(geom.intersection(boundary))
        if clipped.is_empty:
            counts["outside_or_touching"] += 1
            continue
        if not boundary.covers(geom):
            counts["clipped"] += 1
        if clipped.area < settings["minimum_area_m2"]:
            counts["slivers_removed"] += 1
            continue
        rows.append((f"ms-{settings['quadkey']}-{fid}", clipped.area, clipped))

    buildings = gpd.GeoDataFrame(rows, columns=["building_id", "area_m2", "geometry"],
                                 geometry="geometry", crs=frame.crs)
    buildings = buildings.sort_values(["area_m2", "building_id"], ascending=[False, True], ignore_index=True)
    kept = set()
    for i, geom in enumerate(buildings.geometry):
        for j in buildings.sindex.query(geom):
            if j in kept:
                other = buildings.geometry.iloc[j]
                overlap = geom.intersection(other).area
                if overlap >= settings["duplicate_iou"] * (geom.area + other.area - overlap):
                    counts["duplicates_removed"] += 1
                    break
        else:
            kept.add(i)
    counts["retained"] = len(kept)
    return buildings.iloc[sorted(kept)].sort_values("building_id"), dict(counts)


def preview(path, name, boundary, buildings):
    left, bottom, right, top = boundary.bounds
    margin = (right - left) * .025
    view = f"{left-margin} {-top-margin} {right-left+2*margin} {top-bottom+2*margin}"
    ward = boundary.svg(fill_color="#d7eee7")
    roofs = "".join(g.svg(fill_color="#086951") for g in buildings.geometry)
    path.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)} footprint preview</title>
<style>body{{font:1rem system-ui;max-width:65rem;margin:auto;padding:1rem;color:#183b34}}
svg{{width:100%;max-height:75vh}}path{{stroke-width:0.8}}</style>
<h1>{escape(name)}</h1><p>{len(buildings):,} mapped footprints within the historical ward boundary.</p>
<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="North-up ward and footprint map"
viewBox="{view}"><g transform="scale(1,-1)">{ward}{roofs}</g></svg>
<footer>Ward boundary: DataMeet (CC BY 4.0), © OpenStreetMap contributors (ODbL), 2018 snapshot.
Footprints: Microsoft Global ML Building Footprints (CDLA-Permissive-2.0), clipped and cleaned.</footer>
</html>""", encoding="utf-8")


def build(config):
    with config.open("rb") as stream:
        cfg = tomllib.load(stream)
    ward = cfg["ward"]
    raw = ROOT / "data/raw"
    out = ROOT / "data/processed"
    wards = gpd.read_file(cached(raw / "wards.geojson", ward["boundary_url"], ward["boundary_sha256"]))
    selected = wards.loc[wards.name == ward["name"], ["id", "name", "geometry"]].to_crs(4326)
    if len(selected) != 1 or not selected.geometry.is_valid.all():
        raise ValueError("Expected one valid ward polygon")
    if not tile_bounds(ward["quadkey"]).covers(selected.geometry.iloc[0]):
        raise ValueError("Configured tile does not cover the full ward")
    tile = cached(raw / (ward["quadkey"] + ".jsonl.gz"), ward["tile_url"], ward["tile_sha256"])
    crs = cfg["geography"]["metric_crs"]
    boundary = selected.to_crs(crs).geometry.iloc[0]
    # One additional ward span on each side gives context for the tilted map.
    west, south, east, north = boundary.bounds
    extent = box(west-(east-west), south-(north-south), east+(east-west), north+(north-south))
    viewport = gpd.GeoSeries([extent], crs=crs).to_crs(4326).total_bounds
    nearby = gpd.read_file("/vsigzip/" + tile.as_posix(), bbox=tuple(viewport),
                          engine="pyogrio", fid_as_index=True)
    xmin, ymin, xmax, ymax = selected.total_bounds
    frame = nearby.cx[xmin:xmax, ymin:ymax]
    context = nearby.loc[~nearby.intersects(selected.geometry.iloc[0]), ["geometry"]]
    context.to_file(out / "context.geojson", driver="GeoJSON", index=False)
    buildings, counts = clean(frame.to_crs(crs), boundary, ward)
    selected["boundary_label"] = ward["boundary_label"]
    buildings["boundary_label"] = ward["boundary_label"]
    selected.to_file(out / "ward.geojson", driver="GeoJSON", index=False)
    buildings.to_crs(4326).to_file(out / "footprints.geojson", driver="GeoJSON", index=False)
    report = json.dumps({"ward": ward["name"], "boundary_label": ward["boundary_label"], **counts}, indent=2)
    (out / "cleaning.json").write_text(report + "\n", encoding="utf-8")
    preview(out / "preview.html", f"{ward['name']} — {ward['boundary_label']}", boundary, buildings)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/hyderabad.toml")
    build(parser.parse_args().config)
