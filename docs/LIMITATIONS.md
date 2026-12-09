# Limitations

This repository intentionally does not overstate its evidence.

## Withdrawn claim: the bootstrap confidence interval

Earlier versions of this repository reported the endpoint as
**D = -0.055 Ha, 95% CI [-0.0697, -0.0410]**, and argued that because the
interval excluded zero, the contrast was established. **That interval has been
withdrawn.** It was not a confidence interval in any meaningful sense.

### Duplicate sensitivity outputs

`scripts/03_run_classical_calculations.py` read a `structure_suffix` column and
used it only to name its output file. It invoked `run_counterpoise.py` with a
hardcoded `--tier compact_primary` and never passed the suffix through;
`run_counterpoise.py` had no suffix parameter at all, building its cluster stem
as `{system}_{tier}`. A structural variant could not reach the geometry.

Consequently `{system}_dry.json`, `_expanded6A.json`, `_neutral.json` and
`_protonatedN1.json` were byte-identical re-runs of the primary calculation,
differing only in wall-clock time. `analyze_endpoint.py` then resampled these
files as independent replicates. Five of every nine points per system were the
same number, which collapsed the apparent variance and produced the narrow
interval.

The affected files are retained, unused, in `results/classical/_invalidated/`.
The study has **no independent replicates at any fixed computational level**,
so no confidence interval is available from the classical data.

### What replaced it

The endpoint is now evaluated once per distinct level — (tier, method, basis,
embedding) — and uncertainty is reported as the **spread across levels**:

| Level | D (Ha) |
|---|---|
| compact_primary / HF / sto-3g / embed (primary pilot) | -0.0617 |
| compact_primary / HF / sto-3g / no embed | -0.0561 |
| compact_primary / HF / 3-21g / embed | -0.0555 |
| compact_primary / HF / def2-svp / embed | -0.0469 |

D is negative at every level, spanning -0.0469 to -0.0617 Ha (spread 0.0148 Ha,
9.3 kcal/mol). The **direction** of the contrast is therefore robust to basis
set and to NADPH embedding. The **magnitude** is not determined, and a
sensitivity spread is weaker evidence than a replicate-based interval.
`scripts/analyze_endpoint.py` now fails if duplicate pseudo-replicates are
present, and `tests/test_endpoint.py` covers the regression.

## Outstanding limitations

| Limitation | Why it matters | Next step |
|---|---|---|
| Structural sensitivity never computed | `compact_neutral`, `expanded_primary` and `compact_hydrated` tiers are defined but unrun, so protonation, boundary and hydration sensitivity are untested | Build the clusters and run the fixed driver (`docs/RUNBOOK_COMPLETION.md`) |
| Hartree-Fock only | No electron correlation; HF interaction energies of charged clusters are not quantitative | Complete the PBE0/def2-SVP level (1 of 4 systems done) and add a correlated reference |
| WT and L28R clusters differ in net charge | L28R introduces Arg(+1), so the two backgrounds are not charge-matched; the difference-in-differences is intended to cancel this but the cancellation is untested | Report per-background decomposition; consider a charge-neutralised model |
| Quantum result covers WT_TMP only | There is no quantum endpoint; every reported D is classical | Run the three remaining systems |
| Contiguous orbitals 208-213 | Reproducible, but not chemically localized | Compare AVAS/localized choices |
| 100 shots/group, single seed | Large sampling uncertainty, no repeat | Increase shots, repeat across seeds |
| Local noiseless emulator | Does not test hardware noise | Run Helios-1E-lite / H2-Emulator, then selected hardware validation |
| No experiments | No biological or clinical conclusion | Compare against structural and wet-lab evidence |

The optimized measurement workflow is not yet validated by its required
three-circuit exact-equivalence test. The completed baseline result remains the
authoritative finite-shot result.
