"""pandas ile ilişkisel analiz: SQL'deki JOIN'lerin merge karşılıkları ve sağkalım analizi.

Bu modüldeki fonksiyonlar bilinçli olarak SQL view'larıyla aynı sonucu üretecek şekilde yazıldı;
testler iki yolun birebir aynı GANO'yu verdiğini doğrular (SQL ↔ pandas eşliği).
"""
from __future__ import annotations

import sqlite3
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

from .db import table

EXIT = ("ayrıldı", "ilişiği kesildi")


def load(con: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    names = ["faculties", "departments", "instructors", "terms", "students", "courses", "curriculum", "prerequisites",
             "classrooms", "sections", "grade_scale", "enrollments", "term_records", "scholarships", "student_scholarships"]
    return {n: table(n, con) for n in names}


def enrollment_detail(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """v_enrollment_detail'in pandas karşılığı: enrollments ⋈ grade_scale ⋈ sections ⋈ courses."""
    return (t["enrollments"]
            .merge(t["grade_scale"][["letter", "grade_point", "is_passing"]], left_on="letter_grade", right_on="letter",
                   how="inner", validate="many_to_one")
            .merge(t["sections"], on="section_id", how="inner", validate="many_to_one")
            .merge(t["courses"].rename(columns={"department_id": "course_department_id", "code": "course_code",
                                                "name": "course_name"}),
                   on="course_id", how="inner", validate="many_to_one")
            .drop(columns="letter"))


def _sqlite_round(x: float, digits: int = 2) -> float:
    return float(Decimal(x).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def student_gpa(detail: pd.DataFrame) -> pd.DataFrame:
    """v_student_gpa karşılığı: her dersin son denemesi, AKTS ağırlıklı ortalama."""
    latest = (detail.sort_values("term_id")
              .drop_duplicates(["student_id", "course_id"], keep="last"))
    latest = latest.assign(w=latest["grade_point"] * latest["ects"],
                           earned=np.where(latest["is_passing"] == 1, latest["ects"], 0))
    g = latest.groupby("student_id").agg(courses_taken=("course_id", "size"), ects_earned=("earned", "sum"),
                                         wsum=("w", "sum"), ects=("ects", "sum"))
    # SQLite ROUND, double değerin tam ikili açılımını yarımı yukarı yuvarlar (3,925 aslında 3,92499… → 3,92).
    # pandas round "banker's rounding", x*100+0,5 ise çarpmada hata biriktirir; ikisi de yüzlerce öğrencide 0,01 sapar.
    g["gpa"] = [_sqlite_round(v) for v in g["wsum"] / g["ects"]]
    return g[["courses_taken", "ects_earned", "gpa"]].reset_index()


def student_frame(t: dict[str, pd.DataFrame], gpa: pd.DataFrame) -> pd.DataFrame:
    """Öğrenci ⋈ bölüm ⋈ fakülte ⋈ GANO ⋈ burs (LEFT JOIN'ler) — analizlerin ana tablosu."""
    sch = (t["student_scholarships"].merge(t["scholarships"], on="scholarship_id")
           .pivot_table(index="student_id", columns="kind", values="scholarship_id", aggfunc="size", fill_value=0)
           .rename(columns={"başarı": "merit", "ihtiyaç": "need"}).reset_index())
    d = (t["students"]
         .merge(t["departments"][["department_id", "faculty_id", "name", "code"]].rename(columns={"name": "department", "code": "dept_code"}),
                on="department_id", how="left", validate="many_to_one")
         .merge(t["faculties"][["faculty_id", "name"]].rename(columns={"name": "faculty"}), on="faculty_id", how="left")
         .merge(gpa, on="student_id", how="left", validate="one_to_one")
         .merge(sch, on="student_id", how="left"))
    d[["merit", "need"]] = d[["merit", "need"]].fillna(0).astype(int)
    d["start_term"] = 2 * (d["cohort_year"] - 2016) + 1
    d["semesters"] = np.where(d["exit_term_id"].notna(), d["exit_term_id"] - d["start_term"] + 1,
                              18 - d["start_term"] + 1)
    d["left"] = d["status"].isin(EXIT).astype(int)
    d["graduated"] = (d["status"] == "mezun").astype(int)
    return d


# ----------------------------------------------------------------------------- sağkalım
def cumulative_incidence(df: pd.DataFrame, max_t: int = 14) -> pd.DataFrame:
    """Aalen–Johansen kümülatif insidans: mezuniyet ve ayrılma birbirinin rakip olayı.

    Kaplan–Meier'de ayrılanları "sansürlü" saymak mezuniyet olasılığını abartır (ayrılan biri
    bir daha mezun olamaz). Rakip riskler çerçevesinde her dönem t için:
        S(t−1) · (o dönem mezun olan / risk altındaki) → mezuniyet insidansına eklenir
    Hâlâ aktif olan öğrenciler gözlem sonunda sansürlenir (2019+ kohortları).
    """
    t = df["semesters"].to_numpy()
    grad = df["graduated"].to_numpy() == 1
    left = df["left"].to_numpy() == 1
    surv, cif_g, cif_l = 1.0, 0.0, 0.0
    rows = [{"t": 0, "graduated": 0.0, "left": 0.0, "enrolled": 1.0, "at_risk": len(df)}]
    for k in range(1, max_t + 1):
        at_risk = (t >= k).sum()
        if at_risk == 0:
            break
        g = (grad & (t == k)).sum()
        lf = (left & (t == k)).sum()
        cif_g += surv * g / at_risk
        cif_l += surv * lf / at_risk
        surv *= 1 - (g + lf) / at_risk
        rows.append({"t": k, "graduated": cif_g, "left": cif_l, "enrolled": surv, "at_risk": int(at_risk)})
    return pd.DataFrame(rows)


def cif_by(df: pd.DataFrame, col: str) -> dict[str, pd.DataFrame]:
    return {k: cumulative_incidence(g) for k, g in df.groupby(col)}


# ----------------------------------------------------------------------------- tablolar
def grade_distribution(detail: pd.DataFrame) -> pd.Series:
    order = ["AA", "BA", "BB", "CB", "CC", "DC", "DD", "FD", "FF", "DZ"]
    return detail["letter_grade"].value_counts(normalize=True).reindex(order).fillna(0)


def department_summary(students: pd.DataFrame) -> pd.DataFrame:
    s = students[students["cohort_year"] <= 2018]
    out = s.groupby(["faculty", "department"]).agg(
        students=("student_id", "size"), entrance=("entrance_score", "mean"), gpa=("gpa", "mean"),
        graduated=("graduated", "mean"), left=("left", "mean")).reset_index()
    return out.sort_values("entrance", ascending=False)


def attendance_by_slot(detail: pd.DataFrame) -> pd.DataFrame:
    return detail.groupby("start_time").agg(n=("score", "size"), attendance=("attendance_pct", "mean"),
                                            dz=("letter_grade", lambda s: (s == "DZ").mean()),
                                            score=("score", "mean"))


def prereq_pairs(detail: pd.DataFrame, prereqs: pd.DataFrame) -> pd.DataFrame:
    """Her (öğrenci, ders) için ders notu ile ön koşul dersinin son notu (self-join)."""
    latest = (detail.sort_values("term_id").drop_duplicates(["student_id", "course_id"], keep="last")
              [["student_id", "course_id", "score", "term_id"]])
    nxt = detail[detail["attempt_no"] == 1][["student_id", "course_id", "score", "term_id", "instructor_id"]]
    pairs = (nxt.merge(prereqs, on="course_id")
             .merge(latest.rename(columns={"course_id": "prereq_course_id", "score": "prereq_score",
                                           "term_id": "prereq_term"}), on=["student_id", "prereq_course_id"])
             .query("prereq_term < term_id"))
    return pairs
