#!/usr/bin/env python3
"""Decompose the basis-set dependence of the endpoint D.

D is not converged with respect to basis set. It shrinks monotonically from
sto-3g to def2-SVP, and *all* of that drift originates in the L28R pair --
the two WT terms enter D with opposite signs and their basis drifts cancel
almost exactly. This script quantifies that, so the magnitude of D is not
read as settled.

Outputs:
  results/tables/basis_sensitivity.csv   per-system and per-level drift
  results/figures/endpoint_by_level.png  D at each level, verified renderer
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HARTREE_KCAL = 627.509474
SYSTEMS = ("WT_TMP", "WT_4DTMP", "L28R_TMP", "L28R_4DTMP")
BASIS_ORDER = ("sto-3g", "3-21g", "def2-svp")

#: Sign with which each system enters D = (L28R_4DTMP - WT_4DTMP) - (L28R_TMP - WT_TMP)
D_SIGN = {"L28R_4DTMP": +1, "WT_4DTMP": -1, "L28R_TMP": -1, "WT_TMP": +1}


def load(classical_dir: Path) -> dict:
    results = {}
    for path in sorted(glob.glob(str(classical_dir / "*.json"))):
        d = json.loads(Path(path).read_text())
        if "interaction_energy_hartree" not in d:
            continue
        results[(d["system"], d["method"], d["basis"], bool(d["nadph_embedding"]))] = d
    return results


def contrast(values: dict[str, float]) -> float:
    return (values["L28R_4DTMP"] - values["WT_4DTMP"]) - (
        values["L28R_TMP"] - values["WT_TMP"]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--classical-dir", type=Path, default=ROOT / "results/classical")
    parser.add_argument(
        "--table-output", type=Path, default=ROOT / "results/tables/basis_sensitivity.csv"
    )
    parser.add_argument(
        "--figure-output",
        type=Path,
        default=ROOT / "results/figures/endpoint_by_level.png",
    )
    args = parser.parse_args()

    results = load(args.classical_dir)
    rows = []
    for system in SYSTEMS:
        energies = {}
        for basis in BASIS_ORDER:
            key = (system, "HF", basis, True)
            if key in results:
                energies[basis] = results[key]["interaction_energy_hartree"]
        if len(energies) < 2:
            continue
        drift = energies[BASIS_ORDER[-1]] - energies[BASIS_ORDER[0]]
        rows.append(
            {
                "system": system,
                **{f"E_int_{b}": energies.get(b) for b in BASIS_ORDER},
                "drift_sto3g_to_def2svp": drift,
                "sign_in_D": D_SIGN[system],
                "contribution_to_D_drift": D_SIGN[system] * drift,
                "max_scf_cycles": max(
                    comp["cycles"]
                    for basis in energies
                    for comp in results[(system, "HF", basis, True)][
                        "components"
                    ].values()
                ),
            }
        )
    table = pd.DataFrame(rows)
    args.table_output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.table_output, index=False)

    print(table.to_string(index=False))
    print()
    total = table["contribution_to_D_drift"].sum()
    print(f"Net basis drift in D (sto-3g -> def2-svp): {total:+.6f} Ha "
          f"({total * HARTREE_KCAL:+.2f} kcal/mol)")
    wt = table[table["system"].str.startswith("WT")]["contribution_to_D_drift"].sum()
    l28r = table[table["system"].str.startswith("L28R")]["contribution_to_D_drift"].sum()
    print(f"  from the WT pair:   {wt:+.6f} Ha  (the two terms cancel)")
    print(f"  from the L28R pair: {l28r:+.6f} Ha")
    print()
    for basis in BASIS_ORDER:
        values = {
            s: results[(s, "HF", basis, True)]["interaction_energy_hartree"]
            for s in SYSTEMS
            if (s, "HF", basis, True) in results
        }
        if len(values) == 4:
            d = contrast(values)
            print(f"  D({basis:9s}) = {d:+.6f} Ha  ({d * HARTREE_KCAL:+.2f} kcal/mol)")

    # Figure: D at each complete level. Replaces the bar-with-CI plot.
    level_path = ROOT / "results/tables/endpoint_by_level.csv"
    if level_path.exists():
        levels = pd.read_csv(level_path)
        levels = levels[levels["complete"]].copy()
        levels["label"] = levels.apply(
            lambda r: f"{r['method']}/{r['basis']}/"
            f"{'embed' if r['nadph_embedding'] else 'no embed'}",
            axis=1,
        )
        levels = levels.sort_values("D_hartree")
        fig, ax = plt.subplots(figsize=(7.2, 3.6))
        lo, hi = levels["D_hartree"].min(), levels["D_hartree"].max()
        ax.axhspan(lo, hi, color="#2563eb", alpha=0.10,
                   label=f"spread ({hi - lo:.4f} Ha)")
        ax.axhline(0, ls="--", lw=1, color="#111827")
        colors = ["#f59e0b" if r == "primary_pilot" else "#2563eb"
                  for r in levels["role"]]
        ax.vlines(range(len(levels)), 0, levels["D_hartree"], color="#94a3b8", lw=1)
        ax.scatter(range(len(levels)), levels["D_hartree"], s=70, c=colors, zorder=3)
        ax.set_xticks(range(len(levels)))
        ax.set_xticklabels(levels["label"], rotation=20, ha="right", fontsize=9)
        ax.set_ylabel("D (Hartree)")
        ax.set_title("Endpoint D by computational level", fontweight="bold", fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
        ax.margins(y=0.18)
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        fig.text(0.01, 0.015,
                 "Orange = primary pilot. Shaded band is a sensitivity spread "
                 "across levels, NOT a confidence interval.",
                 fontsize=7.5, color="#475569")
        args.figure_output.parent.mkdir(parents=True, exist_ok=True)
        # CreationDate is omitted so the outputs are byte-reproducible; a
        # timestamp would make every regeneration show up as a spurious diff.
        fig.savefig(args.figure_output, dpi=200, metadata={"Software": None})
        fig.savefig(
            args.figure_output.with_suffix(".pdf"), metadata={"CreationDate": None}
        )
        print(f"\nWrote {args.figure_output.relative_to(ROOT)} and .pdf")


if __name__ == "__main__":
    main()
