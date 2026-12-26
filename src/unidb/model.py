"""Erken uyarı modeli: birinci yılın sonunda, 3. yıl bitmeden okulu bırakacak öğrencileri öngörmek.

Tasarım:
  * Gözlem: 2. dönemi tamamlayıp hâlâ kayıtlı olan öğrenci (ilk yılda ayrılanlar zaten ayrıldı).
  * Hedef: 3.–6. dönemler arasında ayrılma ya da ilişik kesilmesi.
  * Özellikler yalnızca 1. yıl sonunda bilinenler: GANO, kazanılan AKTS, kalınan/devamsız ders
    sayısı, devam ortalaması, dönemden döneme ortalama değişimi, giriş puanı, burslar, gelir
    grubu, fakülte. Cinsiyet bilinçli olarak dışarıda bırakıldı (karar desteğinde adalet).
  * Zamana göre doğrulama: 2016–2019 kohortlarıyla eğitim, 2020–2022 kohortlarıyla test.
"""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, precision_recall_curve, roc_auc_score, roc_curve
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .db import read

TRAIN = (2016, 2019)
TEST = (2020, 2022)
NUMERIC = ["gpa_y1", "ects_y1", "fails_y1", "dz_y1", "attendance_y1", "gpa_change", "entrance_score", "need", "merit"]
CATEGORICAL = ["income_group", "faculty"]
LABELS = {"gpa_y1": "1. yıl GANO", "ects_y1": "1. yıl kazanılan AKTS", "fails_y1": "1. yıl kalınan ders",
          "dz_y1": "1. yıl devamsızlıktan kalınan ders", "attendance_y1": "1. yıl devam ortalaması",
          "gpa_change": "Güz → Bahar not değişimi", "entrance_score": "Giriş puanı", "need": "Sosyal Destek Bursu",
          "merit": "Üstün Başarı Bursu", "income_group": "Gelir grubu", "faculty": "Fakülte"}

FEATURE_SQL = """
WITH y1 AS (                                   -- birinci yılın iki dönemi
    SELECT tr.student_id,
           MAX(CASE WHEN tr.semester_no = 2 THEN tr.cumulative_gpa END) AS gpa_y1,
           SUM(tr.ects_earned)                                          AS ects_y1,
           MAX(CASE WHEN tr.semester_no = 2 THEN tr.term_gpa END)
             - MAX(CASE WHEN tr.semester_no = 1 THEN tr.term_gpa END)   AS gpa_change
    FROM term_records tr
    WHERE tr.semester_no <= 2
    GROUP BY tr.student_id
    HAVING COUNT(*) = 2
),
e1 AS (
    SELECT e.student_id,
           SUM(CASE WHEN g.is_passing = 0 THEN 1 ELSE 0 END)   AS fails_y1,
           SUM(CASE WHEN e.letter_grade = 'DZ' THEN 1 ELSE 0 END) AS dz_y1,
           AVG(e.attendance_pct)                                AS attendance_y1
    FROM enrollments e
    JOIN sections s     ON s.section_id = e.section_id
    JOIN students st    ON st.student_id = e.student_id
    JOIN grade_scale g  ON g.letter = e.letter_grade
    WHERE s.term_id <= 2 * (st.cohort_year - 2016) + 2
    GROUP BY e.student_id
),
burs AS (
    SELECT ss.student_id,
           MAX(CASE WHEN sc.kind = 'ihtiyaç' THEN 1 ELSE 0 END) AS need,
           MAX(CASE WHEN sc.kind = 'başarı'  THEN 1 ELSE 0 END) AS merit
    FROM student_scholarships ss JOIN scholarships sc ON sc.scholarship_id = ss.scholarship_id
    GROUP BY ss.student_id
)
SELECT st.student_id, st.cohort_year, st.status, st.exit_term_id, st.entrance_score, st.income_group,
       f.name AS faculty, y1.gpa_y1, y1.ects_y1, y1.gpa_change, e1.fails_y1, e1.dz_y1, e1.attendance_y1,
       COALESCE(burs.need, 0) AS need, COALESCE(burs.merit, 0) AS merit,
       st.exit_term_id - (2 * (st.cohort_year - 2016) + 1) + 1 AS exit_semester
FROM students st
JOIN departments d ON d.department_id = st.department_id
JOIN faculties f   ON f.faculty_id = d.faculty_id
JOIN y1            ON y1.student_id = st.student_id
JOIN e1            ON e1.student_id = st.student_id
LEFT JOIN burs     ON burs.student_id = st.student_id
WHERE st.cohort_year <= 2022
"""


def features(con: sqlite3.Connection) -> pd.DataFrame:
    df = read(FEATURE_SQL, con)
    # 1. yılda ayrılan ya da 2. dönem sonunda mezun olan (olanaksız) öğrenciler dışarıda
    df = df[~((df["exit_semester"].notna()) & (df["exit_semester"] <= 2))].copy()
    left = df["status"].isin(["ayrıldı", "ilişiği kesildi"])
    df["target"] = (left & (df["exit_semester"] <= 6)).astype(int)
    return df.reset_index(drop=True)


def pipeline(kind: str) -> Pipeline:
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
                             ("num", StandardScaler() if kind == "logit" else "passthrough", NUMERIC)])
    if kind == "logit":
        clf = LogisticRegression(max_iter=2000)
    else:
        clf = HistGradientBoostingClassifier(learning_rate=0.05, max_iter=300, max_leaf_nodes=15, min_samples_leaf=50,
                                             l2_regularization=1.0, early_stopping=True, random_state=0)
    return Pipeline([("pre", pre), ("clf", clf)])


def evaluate(name: str, y: np.ndarray, p: np.ndarray) -> dict:
    k = max(1, int(round(len(y) * 0.10)))
    top = np.argsort(-p)[:k]
    fpr, tpr, _ = roc_curve(y, p)
    prec, rec, _ = precision_recall_curve(y, p)
    is_prob = bool(p.min() >= 0 and p.max() <= 1)
    frac, mean = calibration_curve(y, p, n_bins=10, strategy="quantile") if is_prob else (np.array([]), np.array([]))
    captured = y[top].sum() / max(y.sum(), 1)
    return {"name": name, "roc_auc": float(roc_auc_score(y, p)), "pr_auc": float(average_precision_score(y, p)),
            "brier": float(brier_score_loss(y, p)) if is_prob else float("nan"), "precision_top10": float(y[top].mean()),
            "recall_top10": float(captured), "lift_top10": float(y[top].mean() / y.mean()),
            "roc": (fpr, tpr), "pr": (rec, prec), "calibration": (mean, frac)}


def run(con: sqlite3.Connection) -> dict:
    df = features(con)
    tr = df[df["cohort_year"].between(*TRAIN)]
    te = df[df["cohort_year"].between(*TEST)]
    X_tr, X_te = tr[NUMERIC + CATEGORICAL], te[NUMERIC + CATEGORICAL]
    y_tr, y_te = tr["target"].to_numpy(), te["target"].to_numpy()

    # Referans: danışmanların bugün kullandığı basit kural — 1. yıl GANO'su ne kadar düşükse risk o kadar yüksek
    reports = [evaluate("Referans: yalnızca 1. yıl GANO", y_te, -te["gpa_y1"].to_numpy())]
    fitted = {}
    for name, kind in [("Lojistik regresyon", "logit"), ("Gradyan artırma (HistGB)", "hgb")]:
        m = pipeline(kind).fit(X_tr, y_tr)
        fitted[name] = m
        reports.append(evaluate(name, y_te, m.predict_proba(X_te)[:, 1]))
    best = max(reports[1:], key=lambda r: r["pr_auc"])["name"]
    imp = permutation_importance(fitted[best], X_te, y_te, scoring="average_precision", n_repeats=10, random_state=0)
    importance = (pd.DataFrame({"feature": X_te.columns, "mean": imp.importances_mean, "std": imp.importances_std})
                  .assign(label=lambda x: x["feature"].map(LABELS)).sort_values("mean", ascending=False))
    logit = fitted["Lojistik regresyon"]
    names = logit.named_steps["pre"].get_feature_names_out()
    coefs = pd.Series(logit.named_steps["clf"].coef_[0], index=names)
    return {"n_train": len(tr), "n_test": len(te), "rate_train": float(y_tr.mean()), "rate_test": float(y_te.mean()),
            "reports": reports, "best": best, "importance": importance, "logit_coefs": coefs,
            "test": te.assign(risk=fitted[best].predict_proba(X_te)[:, 1])}
