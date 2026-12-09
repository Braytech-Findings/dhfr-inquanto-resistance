# Invalidated counterpoise outputs

These 20 files are retained for provenance only. **They must not be used in any
analysis.** `scripts/analyze_endpoint.py` and
`scripts/collect_classical_results.py` read `results/classical/*.json` and do
not recurse, so this directory is excluded automatically.

## Why they are invalid

Each system has five files here: a bare `{system}.json` plus `_dry`,
`_expanded6A`, `_neutral`, and `_protonatedN1`. The suffixes claim to be
structural sensitivity models — dehydrated, 6 Å-expanded, neutral-ligand, and
N1-protonated variants.

They are not. All five are byte-identical re-runs of the same
`compact_primary` / HF / sto-3g / embedded calculation. Only `elapsed_seconds`
differs between them.

## Cause

`scripts/03_run_classical_calculations.py` read a `structure_suffix` column and
used it **only to name the output file**. It then invoked
`scripts/run_counterpoise.py` with a hardcoded `--tier compact_primary` and
never passed the suffix. `run_counterpoise.py` had no suffix parameter at all;
it builds its cluster stem as `{system}_{tier}`, so a structural variant could
not reach the geometry even in principle.

The structural sensitivity models were therefore never computed.

## Downstream effect

`analyze_endpoint.py` previously treated these files as independent replicates
and bootstrapped over them. Five of every nine points per system were the same
number, which collapsed the apparent variance and produced the reported 95%
interval of [-0.0697, -0.0410] Ha. That interval described the duplication
pattern, not any physical or statistical uncertainty. It has been withdrawn.

## What replaced them

The endpoint is now evaluated once per distinct computational level, and
uncertainty is reported as the spread across those levels. See
`results/tables/endpoint_by_level.csv` and `docs/LIMITATIONS.md`.

The genuine structural sensitivity tiers (`compact_neutral`,
`expanded_primary`, `compact_hydrated`) are defined in
`configs/cluster_models.yaml` and remain **uncomputed**. Running them requires
the processed structures, which are not tracked in this repository. See
`docs/RUNBOOK_COMPLETION.md`.
