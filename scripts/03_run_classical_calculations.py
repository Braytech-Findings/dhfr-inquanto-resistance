#!/usr/bin/env python3
"""Dispatch classical counterpoise evaluations over systems x levels.

A *level* is (tier, method, basis, embedding). Tiers are the frozen structural
models in ``configs/cluster_models.yaml``; each one is a genuinely different
QM cluster, so each must be passed through to ``run_counterpoise.py`` as
``--tier``.

History: an earlier version of this script iterated over a ``structure_suffix``
column derived from processed PDB filenames and used that suffix *only* to name
the output file, always calling ``run_counterpoise.py`` with a hardcoded
``--tier compact_primary``. Every "structural sensitivity" run was therefore a
duplicate of the primary calculation. See ``results/classical/_invalidated/``.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CLUSTER_CONFIG = ROOT / "configs/cluster_models.yaml"
CLUSTERS = ROOT / "data/processed/qm_clusters"
OUTPUT_DIR = ROOT / "results/classical"

SYSTEMS = ("WT_TMP", "WT_4DTMP", "L28R_TMP", "L28R_4DTMP")

#: (method, basis, embed) combinations. The sto-3g embedded run is the
#: prespecified primary pilot; the rest are basis and embedding sensitivities.
ELECTRONIC_LEVELS = (
    ("HF", "sto-3g", True),
    ("HF", "sto-3g", False),
    ("HF", "3-21g", True),
    ("HF", "def2-svp", True),
    ("PBE0", "def2-svp", True),
)


def output_name(system: str, tier: str, method: str, basis: str, embed: bool) -> str:
    label = "embed" if embed else "noembed"
    return f"{system}_{tier}_{method}_{basis.replace('*', 's')}_{label}.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tiers",
        nargs="*",
        help="tier names to run; default is every tier in cluster_models.yaml",
    )
    parser.add_argument(
        "--electronic-levels",
        nargs="*",
        help="levels as METHOD/BASIS/embed|noembed, e.g. HF/sto-3g/embed",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the planned commands without running them",
    )
    args = parser.parse_args()

    python_exe = sys.executable or os.environ.get("PYTHON", "python3")
    config = yaml.safe_load(CLUSTER_CONFIG.read_text())
    tiers = args.tiers or list(config["tiers"])
    unknown = set(tiers) - set(config["tiers"])
    if unknown:
        raise SystemExit(f"Unknown tier(s): {sorted(unknown)}")

    if args.electronic_levels:
        levels = []
        for spec in args.electronic_levels:
            method, basis, embed = spec.split("/")
            levels.append((method, basis, embed == "embed"))
    else:
        levels = list(ELECTRONIC_LEVELS)

    planned, skipped, missing_clusters = [], [], []
    for tier in tiers:
        for system in SYSTEMS:
            if not (CLUSTERS / f"{system}_{tier}.xyz").exists():
                missing_clusters.append(f"{system}_{tier}")
                continue
            for method, basis, embed in levels:
                output = OUTPUT_DIR / output_name(system, tier, method, basis, embed)
                if output.exists():
                    skipped.append(output.name)
                    continue
                cmd = [
                    python_exe,
                    str(ROOT / "scripts/run_counterpoise.py"),
                    "--system",
                    system,
                    "--tier",
                    tier,
                    "--method",
                    method,
                    "--basis",
                    basis,
                    "--output",
                    str(output),
                ]
                if not embed:
                    cmd.append("--no-embedding")
                planned.append(cmd)

    if missing_clusters:
        print(
            "Missing QM clusters (build them with scripts/build_qm_clusters.py):",
            file=sys.stderr,
        )
        for stem in sorted(set(missing_clusters)):
            print(f"  {stem}", file=sys.stderr)
        print(file=sys.stderr)

    print(f"{len(planned)} calculation(s) to run, {len(skipped)} already present.")
    for cmd in planned:
        print("RUN", " ".join(cmd))
        if not args.dry_run:
            subprocess.run(cmd, check=False)

    if args.dry_run:
        print("\nDry run: nothing was executed.")


if __name__ == "__main__":
    main()
