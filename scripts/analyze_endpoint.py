#!/usr/bin/env python3
"""Calculate the prespecified difference-in-differences endpoint.

The endpoint D is evaluated once per *distinct* computational level, where a
level is the tuple (tier, method, basis, nadph_embedding). Uncertainty is
reported as the spread of D across those levels.

No bootstrap confidence interval is produced. An earlier version of this
script resampled the per-system result files as if they were independent
replicates. They are not: they are the same calculation repeated under
different output names (see `docs/LIMITATIONS.md`, "Duplicate sensitivity
outputs"). Bootstrapping them produced an interval that described nothing but
the duplication pattern. Recovering a genuine interval requires either
repeated sampling (finite-shot quantum estimates, which carry real sampling
error) or genuinely distinct structural tiers.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLASSICAL = ROOT / "results/classical"

REQUIRED = {"WT_TMP", "WT_4DTMP", "L28R_TMP", "L28R_4DTMP"}

#: The prespecified primary level. Flagged ``pilot_only``: a minimal basis
#: with no electron correlation is a scaffold, not a quantitative claim.
PRIMARY_LEVEL = ("compact_primary", "HF", "sto-3g", True)

LEVEL_COLUMNS = ("tier", "method", "basis", "nadph_embedding")


def contrast(values: dict[str, float]) -> float:
    """Difference-in-differences: the 4-DTMP effect of L28R minus the TMP effect."""
    return (values["L28R_4DTMP"] - values["WT_4DTMP"]) - (
        values["L28R_TMP"] - values["WT_TMP"]
    )


def load_results(directory: Path) -> pd.DataFrame:
    rows = []
    for path in sorted(directory.glob("*.json")):
        result = json.loads(path.read_text())
        if "interaction_energy_hartree" not in result:
            continue
        rows.append(
            {
                "system_id": result["system"],
                "tier": result["tier"],
                "method": result["method"],
                "basis": result["basis"],
                "nadph_embedding": bool(result["nadph_embedding"]),
                "interaction_energy_hartree": float(
                    result["interaction_energy_hartree"]
                ),
                "converged": bool(result.get("converged", False)),
                "source_file": path.name,
            }
        )
    if not rows:
        raise SystemExit(f"No counterpoise results found in {directory}")
    return pd.DataFrame(rows)


def find_duplicates(frame: pd.DataFrame) -> list[dict[str, object]]:
    """Report files that repeat an identical energy for the same system and level.

    Two files describing the same level and system must not both exist: either
    one is a redundant re-run, or a structural variant failed to reach the
    geometry. Both cases previously went unnoticed.
    """
    seen: dict[tuple, list[tuple[str, float]]] = defaultdict(list)
    for row in frame.itertuples(index=False):
        key = (
            row.system_id,
            row.tier,
            row.method,
            row.basis,
            row.nadph_embedding,
        )
        seen[key].append((row.source_file, row.interaction_energy_hartree))
    duplicates = []
    for key, entries in sorted(seen.items()):
        if len(entries) < 2:
            continue
        energies = {round(energy, 12) for _, energy in entries}
        duplicates.append(
            {
                "system_id": key[0],
                "level": "/".join(str(part) for part in key[1:]),
                "file_count": len(entries),
                "distinct_energies": len(energies),
                "files": sorted(name for name, _ in entries),
            }
        )
    return duplicates


def level_table(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for keys, group in frame.groupby(list(LEVEL_COLUMNS)):
        values: dict[str, float] = {}
        for row in group.itertuples(index=False):
            values.setdefault(row.system_id, row.interaction_energy_hartree)
        missing = REQUIRED - set(values)
        rows.append(
            {
                **dict(zip(LEVEL_COLUMNS, keys, strict=True)),
                "D_hartree": None if missing else contrast(values),
                "systems_present": len(set(values) & REQUIRED),
                "missing_systems": ",".join(sorted(missing)),
                "complete": not missing,
                "role": "primary_pilot"
                if tuple(keys) == PRIMARY_LEVEL
                else "sensitivity",
            }
        )
    return pd.DataFrame(rows).sort_values(["complete", "role"], ascending=[False, True])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--classical-dir",
        type=Path,
        default=CLASSICAL,
        help="directory of counterpoise result JSON files",
    )
    parser.add_argument(
        "--output", type=Path, default=ROOT / "results/tables/endpoint.json"
    )
    parser.add_argument(
        "--table-output",
        type=Path,
        default=ROOT / "results/tables/endpoint_by_level.csv",
    )
    parser.add_argument(
        "--allow-duplicates",
        action="store_true",
        help="report duplicate pseudo-replicates instead of failing",
    )
    args = parser.parse_args()

    frame = load_results(args.classical_dir)
    duplicates = find_duplicates(frame)
    if duplicates and not args.allow_duplicates:
        lines = [
            "Duplicate results detected: more than one file describes the same",
            "(system, tier, method, basis, embedding) level.",
            "",
        ]
        for entry in duplicates:
            lines.append(
                f"  {entry['system_id']:<12} {entry['level']:<34} "
                f"{entry['file_count']} files, "
                f"{entry['distinct_energies']} distinct energy value(s)"
            )
            for name in entry["files"]:
                lines.append(f"      {name}")
        lines += [
            "",
            "These are not replicates. Remove the redundant files, or rebuild the",
            "structural variants as genuine tiers (see configs/cluster_models.yaml)",
            "and re-run scripts/03_run_classical_calculations.py.",
            "Pass --allow-duplicates to emit the report without failing.",
        ]
        raise SystemExit("\n".join(lines))

    table = level_table(frame)
    args.table_output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.table_output, index=False)

    complete = table[table["complete"]]
    if complete.empty:
        raise SystemExit("No level has all four systems; endpoint is undefined.")

    values = complete["D_hartree"].astype(float)
    primary = complete[complete["role"] == "primary_pilot"]
    primary_value = float(primary["D_hartree"].iloc[0]) if not primary.empty else None

    result = {
        "endpoint": "D",
        "definition": "(L28R_4DTMP - WT_4DTMP) - (L28R_TMP - WT_TMP)",
        "units": "hartree",
        "primary_level": "/".join(str(part) for part in PRIMARY_LEVEL),
        "primary_estimate_hartree": primary_value,
        "primary_status": "pilot_only",
        "levels_evaluated": int(len(complete)),
        "range_hartree": [float(values.min()), float(values.max())],
        "spread_hartree": float(values.max() - values.min()),
        "all_levels_same_sign": bool((values < 0).all() or (values > 0).all()),
        "uncertainty_note": (
            "Range across distinct computational levels. This is a sensitivity "
            "spread, not a confidence interval; the study has no independent "
            "replicates at a fixed level."
        ),
        "duplicate_report": duplicates,
        "by_level_table": str(args.table_output.relative_to(ROOT)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(table.to_string(index=False))
    print()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
