"""Uçtan uca akış: veritabanı → SQL sorguları → pandas analizleri → istatistik → model → grafikler → rapor."""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from . import analysis as A
from . import model as M
from . import stats as S
from . import viz as V
from .config import DATA_DIR, DB_PATH, FIGURES, REPORTS, TRUTH
from .db import connect, queries, read, run_query

TABLES = ["faculties", "departments", "instructors", "terms", "students", "courses", "curriculum", "prerequisites",
          "classrooms", "sections", "grade_scale", "enrollments", "term_records", "scholarships", "student_scholarships"]


def ensure_db(path: Path = DB_PATH) -> None:
    if not path.exists():
        from .generate import build
        build(path)


def run_sql_catalog(con, out: Path = REPORTS / "sorgu_sonuclari") -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    meta = []
    for q in queries():
        df, ms = run_query(q, con)
        df.to_csv(out / f"{q.name}.csv", index=False)
        meta.append({"name": q.name, "question": q.question, "concepts": q.concepts, "rows": len(df), "ms": round(ms, 1),
                     "preview": df.head(8)})
    return meta


def compute(con) -> dict:
    t = A.load(con)
    detail = A.enrollment_detail(t)
    gpa = A.student_gpa(detail)
    students = A.student_frame(t, gpa)
    pairs = A.prereq_pairs(detail, t["prerequisites"])
    fe = S.fixed_effects(detail)
    fe_clean = S.fixed_effects(detail[~detail["course_id"].isin(t["prerequisites"]["course_id"])])
    schol = S.scholarship_effect(students)
    tests = S.run_all(students, detail, pairs, fe, fe_clean, schol)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = M.run(con)
    ye = S.year_effects(detail[~detail["course_id"].isin(t["prerequisites"]["course_id"])])
    cif = A.cumulative_incidence(students)
    cif_fac = A.cif_by(students, "faculty")
    low = students[(students["cohort_year"] <= 2019) & (students["merit"] == 0) & (students["income_group"] == "düşük")]
    cif_need = {k: A.cumulative_incidence(g) for k, g in low.groupby("need")}
    old = students[students["cohort_year"] <= 2018]
    grad_6y = float(((old["graduated"] == 1) & (old["semesters"] <= 12)).mean())
    sql_gpa = read("SELECT student_id, gpa FROM v_student_gpa", con)
    parity = sql_gpa.merge(gpa, on="student_id", suffixes=("_sql", "_pd"))
    counts = {n: int(read(f"SELECT COUNT(*) AS n FROM {n}", con)["n"].iat[0]) for n in TABLES}
    return {"t": t, "detail": detail, "students": students, "pairs": pairs, "fe": fe, "fe_clean": fe_clean, "schol": schol,
            "tests": tests, "model": model, "year_effects": ye, "cif": cif, "cif_fac": cif_fac, "cif_need": cif_need,
            "grad_6y": grad_6y, "parity_max_diff": float((parity["gpa_sql"] - parity["gpa_pd"]).abs().max()),
            "parity_n": len(parity), "counts": counts}


def figures(r: dict, out: Path = FIGURES) -> list[Path]:
    V.setup_style()
    t, d, s, fe = r["t"], r["detail"], r["students"], r["fe"]
    tests = {x.id: x for x in r["tests"]}
    truth = pd.read_csv(DATA_DIR / "hidden_instructor_leniency.csv")
    m = fe["instructor_effects"].merge(truth, on="instructor_id")
    sd_true = float(m["leniency"].std())
    dept = s[s["cohort_year"] <= 2021].groupby("department").agg(e=("entrance_score", "mean"), g=("gpa", "mean"))
    rho = float(dept.corr(method="spearman").iat[0, 1])
    facts = {"students": len(s), "departments": int(t["departments"]["annual_quota"].gt(0).sum()),
             "instructors": len(t["instructors"]), "enrollments": len(d), "instructor_sd": fe["instructor_sd"],
             "inflation": r["fe_clean"]["year_slope"], "scholarship_rd": abs(r["schol"]["rd"]), "grad_6y": r["grad_6y"]}
    h4 = tests["H4"]
    jobs = [
        ("00_ozet", lambda: V.summary_card(facts)),
        ("01_er_diyagrami", lambda: V.er_diagram(r["counts"])),
        ("02_ogrenci_akisi", lambda: V.student_flow(r["cif"], r["cif_fac"])),
        ("03_bolumler", lambda: V.departments(s, rho)),
        ("04_hoca_etkisi", lambda: V.instructor_effects(fe["instructor_effects"], truth, fe["instructor_sd"], sd_true)),
        ("05_not_enflasyonu", lambda: V.inflation(r["year_effects"], r["fe_clean"]["year_slope"], fe["year_slope"],
                                                  TRUTH["inflation_per_year"])),
        ("06_onkosul", lambda: V.prerequisite(r["pairs"], h4.extra["naive_slope"], h4.effect)),
        ("07_ders_saati", lambda: V.time_slots(d)),
        ("08_burs_deneyi", lambda: V.scholarship(r["schol"], r["cif_need"][1], r["cif_need"][0])),
        ("09_erken_uyari", lambda: V.early_warning(r["model"])),
        ("10_risk_faktorleri", lambda: V.risk_factors(r["model"]["logit_coefs"], {})),
        ("11_ders_programi", lambda: V.schedule_heatmap(t["sections"])),
    ]
    return [V.save(fn(), name, out) for name, fn in jobs]


def results_json(r: dict, sql_meta: list[dict]) -> dict:
    mo = r["model"]
    fe, fc = r["fe"], r["fe_clean"]
    return {
        "counts": r["counts"],
        "status": r["students"]["status"].value_counts().to_dict(),
        "grade_distribution": {k: round(float(v), 4) for k, v in A.grade_distribution(r["detail"]).items()},
        "mean_gpa": round(float(r["students"]["gpa"].mean()), 3),
        "graduation_6y_2016_2018": round(r["grad_6y"], 4),
        "cif": {int(k): {"graduated": round(float(g), 4), "left": round(float(lf), 4)}
                for k, g, lf in r["cif"][["t", "graduated", "left"]].itertuples(index=False) if k in (8, 10, 12, 14)},
        "sql_pandas_gpa_parity": {"students": r["parity_n"], "max_abs_diff": r["parity_max_diff"]},
        "fixed_effects": {"instructor_sd": fe["instructor_sd"], "instructor_sd_raw": fe["instructor_sd_raw"],
                          "attendance_slope": fe["attendance_slope"], "retake": fe["retake"],
                          "inflation_all_courses": fe["year_slope"], "inflation_no_prereq": fc["year_slope"],
                          "inflation_no_prereq_se": fc["year_se"]},
        "tests": [x.to_dict() for x in r["tests"]],
        "model": {"n_train": mo["n_train"], "n_test": mo["n_test"], "rate_test": mo["rate_test"],
                  "reports": [{k: v for k, v in rep.items() if k not in ("roc", "pr", "calibration")} for rep in mo["reports"]],
                  "importance": mo["importance"][["feature", "label", "mean", "std"]].to_dict("records")},
        "sql": [{k: v for k, v in q.items() if k != "preview"} for q in sql_meta],
    }


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    return o


def run(with_figures: bool = True) -> dict:
    ensure_db()
    con = connect()
    sql_meta = run_sql_catalog(con)
    r = compute(con)
    REPORTS.mkdir(parents=True, exist_ok=True)
    res = _clean(results_json(r, sql_meta))
    (REPORTS / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    r["model"]["test"][["student_id", "cohort_year", "faculty", "gpa_y1", "fails_y1", "risk", "target"]] \
        .sort_values("risk", ascending=False).head(200).to_csv(REPORTS / "erken_uyari_listesi.csv", index=False)
    from .report import write_report
    write_report(res, sql_meta)
    if with_figures:
        figures(r)
    return res
