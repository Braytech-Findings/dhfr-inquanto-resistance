# DHFR InQuanto Resistance: Bioinformatics-Guided Quantum Analysis of Evolution-Resilient DHFR Inhibition

## Abstract

We investigated whether mutation-specific electronic interaction signatures, computed with a reproducible classical and quantum-chemistry workflow, could explain why the L28R DHFR mutation alters the evolutionary response to trimethoprim (TMP) versus 4′-desmethyltrimethoprim (4-DTMP). Using crystallographic DHFR structures from the RCSB PDB (6XG5 and 6XG4), we prepared matched WT and L28R systems, built compact primary QM clusters, and calculated counterpoise-corrected interaction energies at the HF/sto-3g level. The prespecified endpoint contrast was $D = [E_{int}(L28R, 4\text{-}DTMP) - E_{int}(WT, 4\text{-}DTMP)] - [E_{int}(L28R, TMP) - E_{int}(WT, TMP)]$. Evaluating $D$ at each distinct computational level gave values from $-0.0469$ to $-0.0617$ Hartree, with the primary pilot level (HF/sto-3g with NADPH embedding) at $-0.0617$ Hartree. $D$ was negative at every level, indicating a more stabilizing interaction for 4-DTMP in the L28R background than for TMP. We report this range as a sensitivity spread across levels rather than a confidence interval: the study has no independent replicates at a fixed level, and the magnitude of $D$ is not determined by these data.

## Introduction

Dihydrofolate reductase (DHFR) is an essential enzyme in folate metabolism and a longstanding target of antimicrobial chemotherapy. Trimethoprim (TMP) has long been a key inhibitor of bacterial DHFR, while 4′-desmethyltrimethoprim (4-DTMP) has been implicated in divergent evolutionary trajectories in experimental evolution studies. Manna et al. and Plesa et al. reported that resistance landscapes and selection outcomes differ between TMP and 4-DTMP, motivating a mechanistic hypothesis in which the electronic interaction signature of ligand binding differs between the WT and L28R DHFR backgrounds.

The present study links the biological observations from Manna et al. and Plesa et al. to a reproducible computational workflow: crystallographic structures were repaired and prepared, equivalent QM clusters were built in the WT and L28R backgrounds, and classical interaction energies were calculated before additional AVAS/VQE-style analysis. The central quantitative endpoint is the difference-in-differences contrast $D$.

## Methods

### Structure preparation

We used the deposited DHFR–TMP complexes 6XG5 (WT) and 6XG4 (L28R) as the structural anchors. The deposited TMP ligand pose was used as the reference geometry for the modeled 4-DTMP analog, preserving the crystallographic heavy-atom frame. Protein structures were repaired and prepared using the project’s preparation scripts.

### QM clusters and classical energies

Compact primary QM clusters were constructed around the ligand and active-site residues for the four prespecified systems: WT_TMP, WT_4DTMP, L28R_TMP, and L28R_4DTMP. Counterpoise-corrected HF interaction energies were computed for the sto-3g basis, with additional sensitivity checks using 3-21g and def2-svp and with/without Nadph embedding. The resulting interaction energies are summarized in the repository’s classical result files.

Representative HF interaction energies (sto-3g) from the generated outputs were:

- WT_TMP: -0.15610790997561708 Hartree
- WT_4DTMP: -0.1525510057131214 Hartree
- L28R_TMP: -0.004762368025467367 Hartree
- L28R_4DTMP: -0.06286895038397233 Hartree

### AVAS, VQE, and Nexus

The workflow included AVAS-based orbital diagnostics and a VQE stage executed for a single system. For WT_TMP only, a six-orbital active space (contiguous spatial orbital indices 208-213) was mapped to a UCCSD ansatz with 117 parameters and evaluated on the Quantinuum H2-1LE local noiseless emulator over 576 measurement circuits at 100 shots each (57,600 shots total). The ideal state-vector energy was $-2587.9120$ Hartree and the finite-shot estimate was $-2587.9171 \pm 0.0076$ Hartree, a difference of $-5.1$ mHartree (3.2 kcal/mol) from ideal.

This single run is a workflow validation, not a contribution to the endpoint. The three remaining systems were not run, so no quantum estimate of $D$ exists; every endpoint value reported here is classical. No hosted Nexus, noisy-emulator or physical-hardware molecular energy was produced. The active-space choice is contiguous rather than chemically localized and has not been validated against AVAS alternatives. Provenance is recorded in `results/publication/data/verified_quantum_provenance.json`.

## Results

The endpoint was evaluated once per distinct computational level, where a level is the tuple (tier, method, basis, NADPH embedding):

| Level | $D$ (Hartree) |
|---|---|
| compact_primary / HF / sto-3g / embed (primary pilot) | $-0.0617$ |
| compact_primary / HF / sto-3g / no embed | $-0.0561$ |
| compact_primary / HF / 3-21g / embed | $-0.0555$ |
| compact_primary / HF / def2-svp / embed | $-0.0469$ |

$D$ was negative at all four levels, spanning $0.0148$ Hartree ($9.3$ kcal/mol). The *direction* of the contrast is therefore robust to basis set and to the presence of NADPH point-charge embedding; the *magnitude* is not. The direction is consistent with the biological contrast observed in the Manna and Plesa studies.

The magnitude is not converged with respect to basis set. $D$ decreases monotonically from $-0.0617$ Ha (sto-3g) to $-0.0555$ Ha (3-21g) to $-0.0469$ Ha (def2-SVP), a 24% reduction with no plateau, so the complete-basis value is undetermined and may be smaller still.

Decomposing that drift by the sign with which each system enters $D$ shows that it originates entirely in one background. The two WT terms drift by $+0.0177$ Ha each and, entering with opposite signs, cancel to $-2 \times 10^{-6}$ Ha; the difference-in-differences construction behaves exactly as intended there. The whole net drift of $+0.0148$ Ha arises in the L28R pair and is dominated by L28R_TMP ($+0.0175$ Ha).

L28R_TMP is also anomalous in two further respects: its interaction energy at the primary level ($-0.0048$ Ha) is roughly thirty times smaller than either WT system, and its sto-3g environment SCF required 23 cycles against 10-14 for every other component of every other system. This may reflect the genuine disruption of TMP binding that the study hypothesises, or a numerical artifact. These data do not distinguish the two, and the agreement with the hypothesis cannot itself be treated as evidence for the number. Independent re-runs of L28R_TMP are the highest-value next check.

A previous version of this analysis reported a bootstrap 95% confidence interval of $[-0.0697, -0.0410]$ Hartree. That interval has been withdrawn. The files it resampled as replicates were identical re-runs of a single calculation rather than distinct structural models, so the interval reflected a duplication artifact rather than any physical or statistical uncertainty. The cause and the affected files are documented in `docs/LIMITATIONS.md` and `results/classical/_invalidated/`.

The classical HF energies for the four systems were numerically consistent with the endpoint signal. In particular, the L28R background gave a markedly less stabilizing interaction for TMP relative to 4-DTMP, while the WT background showed a more negative interaction energy for both ligands. The resulting contrast is therefore driven by the change in the WT-to-L28R difference between the two ligands.

## Discussion

The present work does not claim a new antibiotic or a direct clinical effect. Instead, it provides a reproducible computational framework linking a biologically motivated resistance contrast to a carefully defined electronic-structure endpoint. The consistently negative $D$ suggests that the L28R mutation can alter the ligand-specific interaction landscape in a manner that is consistent with resistance behavior under 4-DTMP versus TMP.

Several limitations bound that interpretation. All reported values are Hartree-Fock, so electron correlation is absent; the PBE0/def2-SVP level is complete for only one of the four systems. The WT and L28R clusters differ in net charge, because L28R introduces an arginine side chain, and while the difference-in-differences construction is intended to cancel background electrostatics, that cancellation has not been verified. The structural sensitivity tiers defined in `configs/cluster_models.yaml` — neutral-ligand, 4.5 Å-expanded and hydrated — remain uncomputed, so protonation, boundary and hydration sensitivity are untested. Finally, the quantum stage covers a single system (WT_TMP) on a noiseless local emulator, so no quantum estimate of $D$ exists and every reported endpoint value is classical. Full licensed execution of the InQuanto and qnexus pipeline remains an external dependency requiring the proprietary software stack.

## Conclusions

A reproducible classical workflow was assembled around crystallographic DHFR complexes and a prespecified difference-in-differences endpoint. The contrast $D$ was negative at every computational level tested, spanning $-0.0469$ to $-0.0617$ Hartree, which is consistent with the hypothesis that the L28R background shifts the electronic interaction signature in favor of 4-DTMP relative to TMP. The direction of this effect is robust to basis set and embedding; its magnitude, and whether it survives electron correlation, structural variation and a quantum treatment, remains open. These results provide a computational scaffold for follow-up work incorporating a more complete licensed quantum workflow, not a finished quantitative claim.

## Acknowledgements

The authors thank the maintainers of the RCSB PDB, the PlesaLab DHFR repository, and the Nature Communications Manna et al. data resources for enabling the public reproduction workflow. This work also benefited from the open-source community around RDKit, OpenMM, OpenFF, PySCF, and the broader computational chemistry ecosystem.

## References

1. Manna, A. et al. Nature Communications 12, 2949 (2021).
2. Plesa, C. et al. DHFR homolog fitness and gain-of-function rescue data (publicly archived).
3. RCSB Protein Data Bank entries 6XG5 and 6XG4.
4. OpenMM, OpenFF Toolkit, RDKit, PySCF, and InQuanto/qnexus documentation used in the project workflow.
