"""Small reproducible study extracts. Regenerate from publisher inputs via --refresh."""

import gzip
import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

import geopandas as gpd
import numpy as np
import rasterio
import shapely
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw"
T = TypeVar("T")
Settings = dict[str, Any]


def retry(fetch: Callable[[], T]) -> T:
    for delay in (1, 2):
        try:
            return fetch()
        except OSError:
            time.sleep(delay)
    return fetch()


def probes(geoms: Any, side: int) -> tuple[np.ndarray, np.ndarray]:
    """Equal-cell centres within each inset. Represent narrow remnants by an interior point."""
    bounds = shapely.bounds(geoms)
    grid = (np.indices((side, side)).reshape(2, -1).T + 0.5) / side
    xy = bounds[:, None, :2] + (bounds[:, None, 2:] - bounds[:, None, :2]) * grid
    keep = shapely.contains_xy(np.asarray(geoms)[:, None], xy[:, :, 0], xy[:, :, 1])
    missing = ~keep.any(axis=1) & ~shapely.is_empty(geoms)
    xy[missing, 0] = shapely.get_coordinates(shapely.point_on_surface(np.asarray(geoms)[missing]))
    keep[missing, 0] = True
    return np.where(keep)[0], xy[keep]


def sample_height(frame: gpd.GeoDataFrame, settings: Settings) -> list:
    # Google Open Buildings Temporal, limitations: mask height by presence.
    owners, xy = probes(frame.geometry.array, settings["height_grid"])
    with (
        rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="90"),
        rasterio.open(settings["height_url"]) as src,
    ):
        if src.crs != frame.crs or not box(*src.bounds).covers(box(*frame.total_bounds)):
            raise ValueError("Height tile must cover buffered inventory in metric CRS")
        bands = [src.descriptions.index(k) + 1 for k in ("building_height", "building_presence")]
        order = np.lexsort(xy.T)
        values = np.array(list(src.sample(xy[order], indexes=bands)), dtype=float)[np.argsort(order)]
    groups: list[list] = [[] for _ in frame.index]
    for i, pair in zip(owners, values, strict=True):
        if np.isfinite(pair).all() and pair[0] > 0 and settings["presence_min"] <= pair[1] <= 1:
            groups[i].append(float(pair[0]))
    return [float(np.median(g)) if g else None for g in groups]


def snapshot(cfg: Settings, path: Path) -> None:
    from .footprints import cached, tile_bounds
    from .generation import weather

    ward = cfg["ward"]
    roofs = cfg["roof"]
    w = gpd.read_file(cached(RAW / "wards.geojson", ward["boundary_url"], ward["boundary_sha256"]))
    sel = w.loc[w.name == ward["name"], ["id", "name", "geometry"]].to_crs(4326)
    if len(sel) != 1 or not sel.geometry.is_valid.all():
        raise ValueError("Expected one valid ward polygon")
    crs = cfg["geography"]["metric_crs"]
    extent = sel.to_crs(crs).buffer(roofs["buffer_m"]).envelope.to_crs(4326)
    bounds = tuple(extent.total_bounds)
    if not tile_bounds(ward["quadkey"]).covers(box(*bounds)):
        raise ValueError("Need tile covering ward and neighbour buffer")
    tile = cached(RAW / (ward["quadkey"] + ".jsonl.gz"), ward["tile_url"], ward["tile_sha256"])
    nearby = gpd.read_file("/vsigzip/" + tile.as_posix(), bbox=bounds, engine="pyogrio", fid_as_index=True)
    heights = retry(lambda: sample_height(nearby.to_crs(crs), roofs))
    power = {}
    for year in cfg["generation"]["years"]:
        frame = weather(cfg["generation"], year)
        power[year] = frame.to_numpy().tolist()
    payload = {
        "ward": json.loads(sel.to_json()),
        "ids": nearby.index.tolist(),
        "wkb": nearby.geometry.to_wkb(hex=True).tolist(),
        "height": heights,
        "power": power,
        "settings": signature(cfg),
    }
    path.parent.mkdir(exist_ok=True, parents=True)
    body = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode()
    path.write_bytes(gzip.compress(body, mtime=0))
    print(path, hashlib.sha256(body).hexdigest(), flush=True)


def signature(cfg: Settings) -> list:
    return [
        cfg[section][key]
        for section, keys in [
            ("ward", "name boundary_sha256 tile_sha256 quadkey"),
            ("roof", "height_url height_grid presence_min buffer_m"),
            ("generation", "latitude longitude years weather_url"),
        ]
        for key in keys.split()
    ]


def read(cfg: Settings) -> Settings:
    path = ROOT / "data/extracts" / cfg["inputs"]["file"]
    body = gzip.decompress(path.read_bytes())
    if hashlib.sha256(body).hexdigest() != cfg["inputs"]["sha256"]:
        raise ValueError(f"Checksum mismatch in {path}. Review publisher revisions before repinning.")
    data = json.loads(body)
    if data["settings"] != signature(cfg):
        raise ValueError("Input settings differ from snapshot. Regenerate the extract.")
    return data
