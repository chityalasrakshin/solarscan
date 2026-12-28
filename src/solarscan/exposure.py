"""Direct-beam horizon integration. Derivation and limitations in docs/METHODS.md."""

from time import perf_counter
from typing import Any

import numpy as np
import shapely

from .inputs import Settings, probes


def horizon(
    points: np.ndarray, receiver_z: np.ndarray, casters: Any, z: np.ndarray, radius: float, bins: int
) -> np.ndarray:
    """Sample the upper envelope of vertical prisms in grid bearings.

    Ray p+t*u intersects segment a+s*v when t=cross(a-p,v)/cross(u,v)
    and s=cross(a-p,u)/cross(u,v). Retain the steepest rise/run, including
    courtyard edges. The distance cutoff is horizontal, in projected metres.
    """
    polygons, owner = shapely.get_parts(casters, return_index=True)
    rings, parent = shapely.get_rings(polygons, return_index=True)
    coords, ring = shapely.get_coordinates(rings, return_index=True)
    edges = np.flatnonzero(ring[1:] == ring[:-1])
    a = coords[edges]
    v = coords[edges + 1] - a
    top = z[owner[parent[ring[edges]]]]
    tree = shapely.STRtree(shapely.linestrings(np.stack([a, a + v], axis=1)))
    out = np.zeros((bins, len(points)))
    # Partial overlaps can put a probe inside another prism.
    i, j = shapely.STRtree(casters).query(shapely.points(points), predicate="within")
    out[:, i[z[j] > receiver_z[i]]] = np.inf
    # Query each probe once. Enumerate only bearings subtended by each segment,
    # wrapping across north on the shorter arc. Chunk to bound pair arrays.
    factor = bins / (2 * np.pi)
    angles = np.arange(bins) / factor
    for start in range(0, len(points), 512):
        pts = points[start : start + 512]
        i, j = tree.query(shapely.box(*(pts - radius).T, *(pts + radius).T))
        i += start
        taller = top[j] > receiver_z[i]
        i, j = i[taller], j[taller]
        delta = a[j] - points[i]
        left = np.arctan2(*delta.T) * factor
        right = np.arctan2(*(delta + v[j]).T) * factor
        right = left + (right - left + bins / 2) % bins - bins / 2
        first = np.ceil(np.minimum(left, right)).astype(int)
        count = np.floor(np.maximum(left, right)).astype(int) - first + 1
        k = np.repeat(np.arange(len(i)), count)
        b = (first[k] + np.arange(len(k)) - (count.cumsum() - count)[k]) % bins
        ux, uy = np.sin(angles[b]), np.cos(angles[b])
        i, j = i[k], j[k]
        dx, dy = delta[k].T
        vx, vy = v[j].T
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (dx * vy - dy * vx) / (ux * vy - uy * vx)
            slope = (top[j] - receiver_z[i]) / t
        np.maximum.at(out, (b, i), np.where((t >= 0) & (t <= radius), slope, 0))
    return out


def integrate(
    sky: np.ndarray, azimuth: np.ndarray, elevation: np.ndarray, beam: np.ndarray, total: float
) -> np.ndarray:
    """Cumulative direct POA below each horizon. Diffuse and albedo stay available."""
    if not total > 0 or np.any(beam < 0) or beam.sum() > total:
        raise ValueError("Inconsistent annual irradiation")
    bearings = np.rint(azimuth * len(sky) / 360).astype(int) % len(sky)
    result = np.zeros(sky.shape[1])
    for b, slopes in enumerate(sky):
        idx = np.flatnonzero((bearings == b) & (elevation > 0) & (beam > 0))
        idx = idx[np.argsort(elevation[idx])]
        cumulative = np.r_[0, beam[idx].cumsum()]
        result += cumulative[np.searchsorted(np.tan(np.deg2rad(elevation[idx])), slopes)]
    return np.clip(result / total, 0, 1)


def annual(
    interiors: Any,
    casters: Any,
    z: np.ndarray,
    settings: Settings,
    weather: tuple,
    convergence: float,
    bins: int,
) -> tuple[np.ndarray, float]:
    start = perf_counter()
    owners, xy = probes(interiors, settings["shade_grid"])
    slopes = horizon(xy, z[owners], casters, z, settings["buffer_m"], bins)
    az, el, beam, total = weather
    loss = integrate(slopes, az - convergence, el, beam, total)
    counts = np.bincount(owners, minlength=len(interiors))
    means = np.bincount(owners, weights=loss, minlength=len(interiors)) / np.maximum(counts, 1)
    return means, perf_counter() - start
