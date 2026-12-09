# Completion runbook

What remains to finish this study, in order. Everything here must run on a
machine that has the processed structures and the licensed stack. The
structures (`data/raw/`, `data/processed/`) are gitignored and are **not** in
this repository, so none of these steps can run from a clean clone.

Prerequisites: InQuanto 6.1, inquanto-pyscf 2.2, qnexus 0.46, PySCF, and an
authenticated Quantinuum Nexus account.

---

## Stage 0 — Re-examine L28R_TMP (highest value per unit effort)

Run this before anything else; it is cheap and it can invalidate the rest.

`scripts/analyze_basis_sensitivity.py` shows that the whole basis-set drift in
D originates in the L28R pair and is dominated by L28R_TMP. That system is also
nearly non-binding (-0.0048 Ha at the primary level, ~30x smaller than either
WT system) and is the only SCF convergence outlier (23 cycles for its sto-3g
environment, against 10-14 everywhere else).

```bash
python scripts/analyze_basis_sensitivity.py     # reproduce the decomposition
```

Then re-run L28R_TMP from independent SCF starting guesses and at a larger
basis. If its interaction energy moves substantially, D moves with it and the
headline direction must be re-established. If it holds, the result is far
stronger than it is today, because the single largest source of doubt is
removed.

Do not treat agreement with the hypothesis as confirmation here. The
hypothesis predicts weak L28R/TMP binding, which is exactly why a numerical
artifact in that direction would be easy to miss.

## Stage 1 — Rebuild the structures (required by everything else)

```bash
python scripts/download_pdbs.py          # 6XG5 (WT), 6XG4 (L28R)
python scripts/prepare_structure.py      # repair + restrained minimization
python scripts/build_protonation_models.py
python scripts/prepare_protonated_models.py
python scripts/build_water_models.py
python scripts/build_nadph_embedding.py
python scripts/build_qm_clusters.py      # writes data/processed/qm_clusters/
```

Verify: `data/processed/qm_clusters/` should contain 16 `.xyz` files — four
systems across the four tiers in `configs/cluster_models.yaml`.

## Stage 2 — Run the structural sensitivity that was never computed

This is the repair for the duplication defect described in
`docs/LIMITATIONS.md`. The driver is now tier-aware.

```bash
python scripts/03_run_classical_calculations.py --dry-run   # inspect the plan
python scripts/03_run_classical_calculations.py
```

This covers four tiers (`compact_primary`, `compact_neutral`,
`expanded_primary`, `compact_hydrated`) across four systems and five electronic
levels. Results already present are skipped, so the 17 existing
`compact_primary` files are not recomputed.

Completing the PBE0/def2-SVP level matters most: it is currently finished for
WT_4DTMP only, and it is the single data point on whether electron correlation
changes the result.

```bash
python scripts/collect_classical_results.py
python scripts/analyze_endpoint.py
```

`analyze_endpoint.py` **fails** if two files describe the same level. That is
intentional — it is the guard against the original defect. If it fires,
something is writing duplicates again; do not pass `--allow-duplicates` to
silence it without understanding why.

Expected outcome: `results/tables/endpoint_by_level.csv` gains rows for the
three new tiers. If $D$ stays negative across all of them, the direction of
the result is established far more strongly than it is today.

## Stage 3 — Close the quantum endpoint

The quantum stage currently covers WT_TMP only, so there is no quantum $D$.

1. Re-run the orbital recheck and export validated Hamiltonians for the three
   remaining systems (`WT_4DTMP`, `L28R_TMP`, `L28R_4DTMP`) at the same
   six-orbital active space used for WT_TMP.
2. Run each on `H2-1LE` (noiseless) with the same 576-circuit / 100-shot
   protocol, for comparability with the existing WT_TMP record.
3. Compute $D$ from the four quantum energies and compare it against the
   classical value at the matching level.
4. Repeat at higher shot counts and across at least three seeds. This is what
   finally yields a **genuine** confidence interval, since finite-shot
   estimates carry real sampling error — unlike the method variants that the
   withdrawn interval resampled.

Budget note: the WT_TMP run produced ~1.5 GB protocol checkpoints and a 2.3 GB
partitioning file. Plan disk accordingly for four systems.

## Stage 4 — Noise

Nothing in the study has yet been exposed to a noise model.

1. Repeat the four-system protocol on `Helios-1E-lite` and `H2-Emulator`.
2. Apply symmetry post-selection on particle number — the UCCSD ansatz
   conserves it, so trajectories leaving the correct sector can be discarded
   at no modelling cost.
3. Add zero-noise extrapolation and readout-error correction, and report $D$
   with and without mitigation.

The question worth answering: does the $\sim$0.05 Ha endpoint survive realistic
trapped-ion noise, or is it smaller than the error bars? Either answer is
publishable, and the negative answer is the more useful one for anyone
planning hardware time.

## Stage 5 — Validate the active space

`verified_quantum_provenance.json` flags this itself: orbitals 208-213 are a
contiguous index block, not a chemically motivated selection. Compare against
AVAS and localized alternatives (`scripts/validate_active_space.py`,
`scripts/04_run_avas_and_vqe.py`) before any hardware submission.

## Stage 6 — Human sign-off gates

Two gates from `docs/master_plan_status.md` are still open and cannot be
automated:

- Side-by-side inspection of the deposited PDB alternate conformers and NADPH.
- 2D depiction sign-off for the TMP and 4-DTMP ligand identities.

---

## Not required

Hosted Nexus execution and physical hardware remain gated behind Stages 2-5.
There is no reason to spend credits until the noiseless four-system endpoint
and the noise study are complete.
