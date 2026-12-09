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

## The magnitude of D is not basis-converged

`scripts/analyze_basis_sensitivity.py` quantifies this. D shrinks monotonically
as the basis improves:

| Basis (HF, embedded) | D (Ha) | D (kcal/mol) |
|---|---|---|
| sto-3g | -0.0617 | -38.69 |
| 3-21g | -0.0555 | -34.84 |
| def2-SVP | -0.0469 | -29.42 |

That is a 24% reduction from sto-3g to def2-SVP with no sign of a plateau, so
the complete-basis value is unknown and is plausibly smaller still. **No
magnitude for D should be quoted as settled**, and the primary pilot level
(sto-3g) is the furthest from converged of the three.

### All of the drift comes from the L28R pair

Decomposing the drift by the sign with which each system enters D:

| System | drift sto-3g to def2-SVP (Ha) | sign in D | contribution |
|---|---|---|---|
| WT_TMP | +0.017699 | +1 | +0.017699 |
| WT_4DTMP | +0.017700 | -1 | -0.017700 |
| L28R_TMP | -0.017504 | -1 | **+0.017504** |
| L28R_4DTMP | -0.002728 | +1 | -0.002728 |

The two WT terms cancel to -0.000002 Ha — the difference-in-differences
construction works exactly as intended for that background. The entire net
drift of +0.014776 Ha arises in the L28R pair, and is dominated by
**L28R_TMP** alone.

### L28R_TMP is the weak link

L28R_TMP warrants direct scrutiny before any further work builds on D:

- Its interaction energy at the primary level (-0.0048 Ha) is roughly 30x
  smaller than either WT system — it is nearly non-binding.
- Its basis drift runs **opposite** in sign to both WT systems.
- Its sto-3g environment SCF took **23 cycles**, against 10-14 for every other
  component of every other system — the only convergence outlier in the set.

Whether that reflects real physics (L28R genuinely disrupting TMP binding,
which is the study's hypothesis) or a numerical artifact is **not established
by these data**. The hypothesis predicts the direction, which is exactly why
it cannot also be used as evidence that the number is right. Re-running
L28R_TMP from independent SCF starting guesses, and at a larger basis, is the
single highest-value check available.

## Outstanding limitations

| Limitation | Why it matters | Next step |
|---|---|---|
| Structural sensitivity never computed | `compact_neutral`, `expanded_primary` and `compact_hydrated` tiers are defined but unrun, so protonation, boundary and hydration sensitivity are untested | Build the clusters and run the fixed driver (`docs/RUNBOOK_COMPLETION.md`) |
| D not basis-converged | Magnitude shrinks 24% from sto-3g to def2-SVP with no plateau | Add a larger basis; treat magnitude as undetermined |
| L28R_TMP anomaly | Drives all basis drift in D; nearly non-binding; only SCF convergence outlier (23 cycles) | Re-run from independent SCF guesses and at larger basis |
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
