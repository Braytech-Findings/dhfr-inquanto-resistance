import pandas as pd

from scripts.analyze_endpoint import contrast, find_duplicates, level_table


def test_difference_in_differences_sign():
    values = {"WT_TMP": -10.0, "L28R_TMP": -9.0, "WT_4DTMP": -8.0, "L28R_4DTMP": -7.5}
    assert contrast(values) == -0.5


def _row(system, energy, source, basis="sto-3g"):
    return {
        "system_id": system,
        "tier": "compact_primary",
        "method": "HF",
        "basis": basis,
        "nadph_embedding": True,
        "interaction_energy_hartree": energy,
        "converged": True,
        "source_file": source,
    }


def test_find_duplicates_flags_repeated_level():
    """Regression: structural-variant files that were identical re-runs.

    `_dry`, `_expanded6A`, `_neutral` and `_protonatedN1` all resolved to the
    same compact_primary calculation, then were bootstrapped as replicates.
    """
    frame = pd.DataFrame(
        [
            _row("WT_TMP", -0.156, "WT_TMP.json"),
            _row("WT_TMP", -0.156, "WT_TMP_dry.json"),
            _row("WT_TMP", -0.156, "WT_TMP_expanded6A.json"),
        ]
    )
    duplicates = find_duplicates(frame)
    assert len(duplicates) == 1
    assert duplicates[0]["file_count"] == 3
    assert duplicates[0]["distinct_energies"] == 1


def test_find_duplicates_accepts_distinct_levels():
    frame = pd.DataFrame(
        [
            _row("WT_TMP", -0.156, "a.json", basis="sto-3g"),
            _row("WT_TMP", -0.150, "b.json", basis="3-21g"),
        ]
    )
    assert find_duplicates(frame) == []


def test_level_table_marks_incomplete_levels():
    frame = pd.DataFrame(
        [
            _row("WT_TMP", -0.156, "a.json"),
            _row("WT_4DTMP", -0.153, "b.json"),
            _row("L28R_TMP", -0.005, "c.json"),
        ]
    )
    table = level_table(frame)
    assert not table["complete"].any()
    assert "L28R_4DTMP" in table["missing_systems"].iloc[0]


def test_level_table_computes_complete_level():
    frame = pd.DataFrame(
        [
            _row("WT_TMP", -10.0, "a.json"),
            _row("L28R_TMP", -9.0, "b.json"),
            _row("WT_4DTMP", -8.0, "c.json"),
            _row("L28R_4DTMP", -7.5, "d.json"),
        ]
    )
    table = level_table(frame)
    assert table["complete"].all()
    assert table["D_hartree"].iloc[0] == -0.5


def test_d_sign_decomposition_matches_contrast():
    """The per-system signs used in basis-drift attribution must reproduce D.

    analyze_basis_sensitivity attributes drift to each system via D_SIGN. If
    those signs disagreed with contrast(), the attribution would be wrong in a
    way that is invisible in the output.
    """
    from scripts.analyze_basis_sensitivity import D_SIGN

    low = {"WT_TMP": -0.156, "WT_4DTMP": -0.153, "L28R_TMP": -0.005, "L28R_4DTMP": -0.063}
    high = {"WT_TMP": -0.138, "WT_4DTMP": -0.135, "L28R_TMP": -0.022, "L28R_4DTMP": -0.066}

    attributed = sum(D_SIGN[s] * (high[s] - low[s]) for s in low)
    direct = contrast(high) - contrast(low)
    assert abs(attributed - direct) < 1e-12
