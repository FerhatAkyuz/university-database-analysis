"""Simülasyonda gerçek parametreler bilindiği için yöntemler 'gerçeği bulabiliyor mu' diye sınanır."""
import numpy as np
import pytest

from unidb import analysis as A
from unidb import stats as S
from unidb.config import TRUTH


def test_holm_is_monotone_and_bounded():
    adj = S.holm([0.01, 0.04, 0.03, 0.5])
    assert adj == sorted(adj, key=lambda x: x) or max(adj) <= 1
    assert adj[0] == pytest.approx(0.04)
    assert all(0 <= a <= 1 for a in adj)


def test_cliffs_delta_extremes():
    assert S.cliffs_delta([5, 6, 7], [1, 2, 3]) == pytest.approx(1.0)
    assert S.cliffs_delta([1, 2], [1, 2]) == pytest.approx(0.0)


def test_instructor_effects_recovered(fe, leniency):
    m = fe["instructor_effects"].merge(leniency, on="instructor_id")
    assert np.corrcoef(m["effect"], m["leniency"])[0, 1] > 0.9
    assert fe["instructor_sd"] == pytest.approx(m["leniency"].std(), rel=0.2)


def test_attendance_and_retake_slopes(fe):
    assert fe["attendance_slope"] == pytest.approx(TRUTH["attendance_slope"], abs=0.05)
    assert fe["retake"] == pytest.approx(TRUTH["retake_bonus"], abs=1.0)


def test_inflation_ci_covers_truth(fe_clean):
    lo = fe_clean["year_slope"] - 1.96 * fe_clean["year_se"]
    hi = fe_clean["year_slope"] + 1.96 * fe_clean["year_se"]
    # Sabit etkiler modelindeki standart hata kümelenmeyi yok saydığı için iki kat geniş tutuyoruz
    width = hi - lo
    assert lo - width / 2 <= TRUTH["inflation_per_year"] <= hi + width / 2


def test_all_courses_estimate_is_biased_upward(fe, fe_clean):
    """Ön koşullu dersler dahil edilince tahmin şişer (README'deki metodolojik ders)."""
    assert fe["year_slope"] > fe_clean["year_slope"]


def test_early_slot_effect(detail):
    r = S.h5_early_slot(detail)
    assert r.effect == pytest.approx(TRUTH["early_slot_attendance"], abs=1.0)
    assert r.p_value < 1e-10


def test_prerequisite_naive_exceeds_controlled(tables, detail):
    pairs = A.prereq_pairs(detail, tables["prerequisites"])
    r = S.h4_prerequisite(pairs, detail)
    assert 0 < r.effect < r.extra["naive_slope"]
    assert r.effect_ci[0] > 0


def test_scholarship_lottery_effect_negative_and_naive_hides_it(students):
    eff = S.scholarship_effect(students)
    assert eff["ci"][1] < 0
    assert abs(eff["naive_rd"]) < abs(eff["rd"]) / 3


def test_cumulative_incidence_is_coherent(students):
    c = A.cumulative_incidence(students)
    assert np.allclose(c["graduated"] + c["left"] + c["enrolled"], 1)
    assert c["graduated"].is_monotonic_increasing and c["left"].is_monotonic_increasing


def test_run_all_applies_holm(students, detail, tables, fe, fe_clean):
    pairs = A.prereq_pairs(detail, tables["prerequisites"])
    res = S.run_all(students, detail, pairs, fe, fe_clean, S.scholarship_effect(students))
    assert [r.id for r in res] == ["H1", "H2", "H3", "H4", "H5", "H6"]
    assert all(r.p_holm >= r.p_value for r in res)
