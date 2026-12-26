"""Rebuild all ward outputs from the configured source data."""
import argparse
from pathlib import Path

from footprints import ROOT, build as footprints
from generation import run as generation
from payback import run as payback
from recommender import run as recommendations
from roofs import run as roofs
from webmap import build as webmap
from validation import run as validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/hyderabad.toml")
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--validation", type=Path)
    args = parser.parse_args()
    footprints(args.config)
    roofs(args.config, args.calibration)
    generation(args.config)
    payback(args.config)
    processed = ROOT / "data/processed"
    recommendations(processed)
    webmap(processed, ROOT / "web/data")
    if args.validation:
        validate(args.config, args.validation)


if __name__ == "__main__":
    main()
