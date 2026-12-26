"""İstatistiksel testler ve modeller.

Simüle veride gerçek parametreler (config.TRUTH) bilindiği için her yöntem iki kez sınanır:
  1. Klasik soru: etki var mı, ne kadar büyük? (p değeri + etki büyüklüğü + güven aralığı)
  2. Doğrulama: tahmin, veriyi üreten gerçek değere ne kadar yakın?
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy import stats as st

from .config import TRUTH
from .fmt import tr_num, tr_pct

RNG_SEED = 7


@dataclass
class TestResult:
    id: str
    hypothesis: str
    test: str
    statistic: float
    p_value: float
    effect_name: str
    effect: float
    effect_ci: tuple[float, float] | None
    n: int
    interpretation: str
    truth: float | None = None
    p_holm: float | None = None
    extra: dict | None = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["effect_ci"] = list(self.effect_ci) if self.effect_ci else None
        return d


def holm(p: list[float]) -> list[float]:
    order = np.argsort(p)
    adj, run = np.empty(len(p)), 0.0
    for rank, i in enumerate(order):
        run = max(run, (len(p) - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj.tolist()


def cliffs_delta(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = st.mannwhitneyu(a, b).statistic
    return float(2 * u / (len(a) * len(b)) - 1)


def delta_label(d: float) -> str:
    d = abs(d)
    return "ihmal edilebilir" if d < 0.147 else "küçük" if d < 0.33 else "orta" if d < 0.474 else "büyük"


def eps_label(e: float) -> str:
    return "ihmal edilebilir" if e < 0.01 else "küçük" if e < 0.08 else "orta" if e < 0.26 else "büyük"


# ============================================================================ H1 bölüm farkı
def h1_department_gpa(students: pd.DataFrame) -> TestResult:
    d = students[(students["cohort_year"] <= 2021) & students["gpa"].notna()]
    groups = [g["gpa"].to_numpy() for _, g in d.groupby("department")]
    h, p = st.kruskal(*groups)
    eps = float(h / (len(d) - 1))
    med = d.groupby("department")["gpa"].median().sort_values()
    rho = st.spearmanr(d.groupby("department")["entrance_score"].mean(), d.groupby("department")["gpa"].mean()).statistic
    return TestResult(
        "H1", "Genel not ortalaması (GANO) bölümlere göre farklıdır", "Kruskal–Wallis H", float(h), float(p), "ε²", eps,
        None, len(d),
        f"Bölüm, GANO'daki sıra varyansının {tr_pct(eps, 1)} kadarını açıklıyor ({eps_label(eps)} etki). Medyan GANO en düşük "
        f"{med.index[0]} ({tr_num(med.iloc[0], 2)}), en yüksek {med.index[-1]} ({tr_num(med.iloc[-1], 2)}). Bölümlerin ortalama "
        f"giriş puanı ile ortalama GANO'su arasındaki sıra korelasyonu ρ = {tr_num(rho, 2)}: yüksek puanlı bölümlerin "
        "öğrencileri zor derslere rağmen daha yüksek ortalama yapıyor.")


# ============================================================================ sabit etkiler modeli
def _demean(v: np.ndarray, groups: list[np.ndarray], counts: list[np.ndarray], tol: float = 1e-8, max_iter: int = 500) -> np.ndarray:
    """Alternatif izdüşüm: vektörden öğrenci, ders ve hoca ortalamalarını yakınsayana kadar sırayla çıkarır.

    Yüksek boyutlu sabit etkili modellerin (ekonometride reghdfe) standart çözümüdür; 15 bin
    kukla değişkenli matrisi hiç kurmadan aynı katsayıları verir.
    """
    r = v.astype(float).copy()
    for _ in range(max_iter):
        before = r.copy()
        for g, c in zip(groups, counts):
            r -= (np.bincount(g, weights=r, minlength=len(c)) / c)[g]
        if np.max(np.abs(r - before)) < tol:
            break
    return r


def fixed_effects(detail: pd.DataFrame) -> dict:
    """Puan = öğrenci + ders + hoca sabit etkileri + β·yıl + γ·devam + δ·tekrar + hata.

    Öğrenci etkisi gözlenmeyen yeteneği ve kohortu, ders etkisi zorluğu, hoca etkisi not verme
    cömertliğini emer. Eğimler Frisch–Waugh–Lovell ile (arındırılmış değişkenler üzerinde OLS),
    sabit etkiler ise geri-uydurma (backfitting) ile bulunur.
    """
    d = detail.reset_index(drop=True)
    stu = d["student_id"].astype("category").cat.codes.to_numpy()
    crs = d["course_id"].astype("category").cat.codes.to_numpy()
    ins_cat = d["instructor_id"].astype("category")
    ins = ins_cat.cat.codes.to_numpy()
    groups = [stu, crs, ins]
    counts = [np.bincount(g).astype(float) for g in groups]
    y = d["score"].to_numpy(float)
    X = np.column_stack([(d["term_id"].to_numpy() - 1) // 2,                      # yıl
                         d["attendance_pct"].to_numpy() - 88.0,
                         (d["attempt_no"].to_numpy() > 1).astype(float)])
    y_d = _demean(y, groups, counts)
    X_d = np.column_stack([_demean(X[:, k], groups, counts) for k in range(X.shape[1])])
    beta, *_ = np.linalg.lstsq(X_d, y_d, rcond=None)
    e = y_d - X_d @ beta
    n_fe = sum(len(c) for c in counts) - 2
    dof = len(y) - n_fe - X.shape[1]
    sigma2 = float(e @ e / dof)
    cov = sigma2 * np.linalg.inv(X_d.T @ X_d)

    # Sabit etkileri geri-uydurma ile çöz: r = y − Xβ = a_öğrenci + c_ders + h_hoca + e
    r = y - X @ beta
    fe = [np.zeros(len(c)) for c in counts]
    for _ in range(300):
        old = fe[2].copy()
        for k in range(3):
            others = sum(fe[j][groups[j]] for j in range(3) if j != k)
            fe[k] = np.bincount(groups[k], weights=r - others, minlength=len(counts[k])) / counts[k]
        if np.max(np.abs(fe[2] - old)) < 1e-7:
            break
    ins_eff = fe[2] - fe[2].mean()
    # Ampirik Bayes düzeltmesi: tahmin varyansı = gerçek varyans + örnekleme gürültüsü (≈ σ²/n)
    noise_var = float(np.mean(sigma2 / counts[2]))
    return {"year_slope": float(beta[0]), "year_se": float(np.sqrt(cov[0, 0])),
            "attendance_slope": float(beta[1]), "attendance_se": float(np.sqrt(cov[1, 1])),
            "retake": float(beta[2]), "sigma": float(np.sqrt(sigma2)), "dof": int(dof),
            "instructor_effects": pd.DataFrame({"instructor_id": ins_cat.cat.categories.to_numpy(), "effect": ins_eff,
                                                "n": counts[2].astype(int)}),
            "instructor_sd_raw": float(ins_eff.std(ddof=1)),
            "instructor_sd": float(np.sqrt(max(ins_eff.var(ddof=1) - noise_var, 0.0))),
            "score_sd": float(y.std())}


def h2_instructor(fe: dict) -> TestResult:
    eff = fe["instructor_effects"]
    sd, raw = fe["instructor_sd"], fe["instructor_sd_raw"]
    share = sd ** 2 / fe["score_sd"] ** 2
    # Hoca etkileri sıfır mı? Etkilerin ağırlıklı kareler toplamı ki-kare ile karşılaştırılır
    chi = float(((eff["effect"] ** 2) * eff["n"]).sum() / fe["sigma"] ** 2)
    df = len(eff) - 1
    p = float(st.chi2.sf(chi, df))
    q10, q90 = np.quantile(eff["effect"], [0.1, 0.9])
    return TestResult(
        "H2", "Aynı dersi aynı öğrenci profiline veren hocalar arasında not farkı vardır",
        "Sabit etkiler modeli + Wald ki-kare", chi, p, "hoca std (puan)", sd, None, int(eff["n"].sum()),
        f"Öğrenci yeteneği ve ders zorluğu sabitken hocalar arasındaki not cömertliği farkının standart sapması "
        f"{tr_num(sd, 2)} puan (ham tahmin {tr_num(raw, 2)}, örnekleme gürültüsünden arındırılmış). En cömert %10'luk "
        f"dilim ile en katı %10'luk dilim arasında yaklaşık {tr_num(q90 - q10, 1)} puan fark var; bu, bir harf notu "
        f"aralığından (5 puan) büyük. Toplam puan varyansının {tr_pct(share, 1)} kadarı hocadan geliyor. Model ayrıca "
        f"devamda +10 puanın nota +{tr_num(10 * fe['attendance_slope'], 1)} puan eklediğini gösteriyor.",
        truth=TRUTH["instructor_sd"])


def h3_inflation(fe_clean: dict, fe_all: dict) -> TestResult:
    """Not enflasyonu: ön koşulsuz derslerde tahmin edilir.

    Ön koşulu olan derslerde 'özgül başarı aktarımı' zamanla değişen ve modelde olmayan bir
    değişken gibi davranır: ön koşulu geçenler o derste şansı yaver gidenlerdir ve bu avantaj
    sonraki yılların derslerine taşınır. Sonuç, yıl katsayısında sahte bir artıştır. Bu yüzden
    eğilim yalnızca ön koşul zincirinde olmayan derslerden tahmin edilir; tüm derslerle yapılan
    tahmin karşılaştırma için raporlanır.
    """
    b, se = fe_clean["year_slope"], fe_clean["year_se"]
    z = b / se
    p = float(2 * st.norm.sf(abs(z)))
    ci = (b - 1.96 * se, b + 1.96 * se)
    return TestResult(
        "H3", "Aynı öğrenci, aynı ders ve aynı hoca sabitken notlar yıllar içinde yükseliyor (not enflasyonu)",
        "Yüksek boyutlu sabit etkiler modeli", z, p, "puan / yıl", b, ci, fe_clean["dof"],
        f"Yılda {tr_num(b, 2)} puan (%95 GA {tr_num(ci[0], 2)}–{tr_num(ci[1], 2)}): 8 yılda yaklaşık {tr_num(8 * b, 1)} puan, "
        f"neredeyse bir harf notu. Tüm derslerle yapılan tahmin {tr_num(fe_all['year_slope'], 2)} çıkıyor ve yanlı: ön koşul "
        "zincirlerindeki başarı aktarımı zamanla birikerek yıl etkisi gibi görünüyor. Ham yıllık ortalama ise artışın yaklaşık "
        "yarısını gösteriyor; çünkü yıllar ilerledikçe ortalamaya farklı sınıf düzeyleri, dersler ve öğrenci profilleri karışıyor "
        "(bileşim etkisi).",
        truth=TRUTH["inflation_per_year"])


# ============================================================================ H4 ön koşul
def h4_prerequisite(pairs: pd.DataFrame, detail: pd.DataFrame) -> TestResult:
    """Ön koşul notu sonraki dersi öngörür mü, yoksa ikisi de yetenekten mi geliyor?

    Saf eğim, yetenek nedeniyle şişer. Öğrencinin bu iki ders dışındaki tüm derslerdeki ortalaması
    (yetenek göstergesi) ve ders ortalaması kontrol edilince kalan eğim, ön koşulun özgül katkısıdır.
    """
    import statsmodels.formula.api as smf

    tot = detail.groupby("student_id")["score"].agg(["sum", "count"])
    p = pairs.merge(tot, left_on="student_id", right_index=True)
    p = p[p["count"] > 6].copy()
    p["ability"] = (p["sum"] - p["score"] - p["prereq_score"]) / (p["count"] - 2)
    p["course_mean"] = p.groupby("course_id")["score"].transform("mean")
    p["prereq_mean"] = p.groupby("prereq_course_id")["prereq_score"].transform("mean")
    p["y"] = p["score"] - p["course_mean"]
    p["x"] = p["prereq_score"] - p["prereq_mean"]
    p["a"] = p["ability"] - p["ability"].mean()
    naive = smf.ols("y ~ x", data=p).fit(cov_type="cluster", cov_kwds={"groups": p["student_id"]})
    ctrl = smf.ols("y ~ x + a", data=p).fit(cov_type="cluster", cov_kwds={"groups": p["student_id"]})
    b, (lo, hi) = float(ctrl.params["x"]), ctrl.conf_int().loc["x"].tolist()
    return TestResult(
        "H4", "Ön koşul dersindeki başarı, yetenek sabitken bile sonraki dersin notunu yükseltir",
        "OLS, öğrenci kümeli standart hata", float(ctrl.tvalues["x"]), float(ctrl.pvalues["x"]),
        "eğim (kontrollü)", b, (lo, hi), int(ctrl.nobs),
        f"Saf modelde ön koşulda +10 puan sonraki derste +{tr_num(10 * naive.params['x'], 1)} puanla birlikte gidiyor. "
        f"Ancak bunun büyük kısmı yetenek: öğrencinin diğer derslerdeki ortalaması kontrol edilince etki +{tr_num(10 * b, 1)} "
        f"puana iniyor (%95 GA {tr_num(10 * lo, 1)}–{tr_num(10 * hi, 1)}). Kalan kısım ön koşul dersinin kendine özgü katkısı.",
        truth=None, extra={"naive_slope": float(naive.params["x"])})


# ============================================================================ H5 ders saati
def h5_early_slot(detail: pd.DataFrame) -> TestResult:
    early = detail.loc[detail["start_time"] == "08:30", "attendance_pct"].to_numpy()
    other = detail.loc[detail["start_time"] != "08:30", "attendance_pct"].to_numpy()
    u, p = st.mannwhitneyu(early, other)
    delta = cliffs_delta(early, other)
    diff = early.mean() - other.mean()
    se = np.sqrt(early.var(ddof=1) / len(early) + other.var(ddof=1) / len(other))
    dz_e = (detail.loc[detail["start_time"] == "08:30", "letter_grade"] == "DZ").mean()
    dz_o = (detail.loc[detail["start_time"] != "08:30", "letter_grade"] == "DZ").mean()
    return TestResult(
        "H5", "08:30 derslerinde devam oranı diğer saatlerden düşüktür", "Mann–Whitney U", float(u), float(p),
        "ortalama fark (puan)", float(diff), (float(diff - 1.96 * se), float(diff + 1.96 * se)), len(detail),
        f"08:30 derslerinde ortalama devam {tr_num(abs(diff), 1)} puan düşük (Cliff's δ = {tr_num(delta, 2)}, {delta_label(delta)}). "
        f"Etkisi en çok devamsızlıktan kalmada görülüyor: 08:30'da {tr_pct(dz_e, 1)}, diğer saatlerde {tr_pct(dz_o, 1)} "
        f"({tr_num(dz_e / dz_o, 1)} kat). Şubeler saatlere rastgele atandığı için bu fark nedensel okunabilir.",
        truth=TRUTH["early_slot_attendance"])


# ============================================================================ H6 burs (doğal deney)
def _risk_diff(a: np.ndarray, b: np.ndarray):
    pa, pb = a.mean(), b.mean()
    se = np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b))
    return pa - pb, (pa - pb - 1.96 * se, pa - pb + 1.96 * se), pa, pb


def scholarship_effect(students: pd.DataFrame) -> dict:
    """Sosyal Destek Bursu dar gelirli öğrenciler arasında kurayla dağıtılıyor → doğal deney.

    Saf karşılaştırma (tüm öğrenciler, burslu vs bursuz) yanıltıcıdır: burs alanların hepsi dar
    gelirlidir ve dar gelir kendi başına riskli. Doğru karşılaştırma yalnızca kuraya girenler arasında.
    """
    d = students[(students["cohort_year"] <= 2019) & (students["merit"] == 0)]
    naive_t = d.loc[d["need"] == 1, "left"].to_numpy()
    naive_c = d.loc[d["need"] == 0, "left"].to_numpy()
    low = d[d["income_group"] == "düşük"]
    t = low.loc[low["need"] == 1, "left"].to_numpy()
    c = low.loc[low["need"] == 0, "left"].to_numpy()
    rd, ci, pt, pc = _risk_diff(t, c)
    nrd, nci, npt, npc = _risk_diff(naive_t, naive_c)
    table = np.array([[t.sum(), len(t) - t.sum()], [c.sum(), len(c) - c.sum()]])
    chi2, p, _, _ = st.chi2_contingency(table, correction=False)
    return {"rd": rd, "ci": ci, "p_t": pt, "p_c": pc, "n_t": len(t), "n_c": len(c), "chi2": chi2, "p": p,
            "naive_rd": nrd, "naive_ci": nci, "naive_p_t": npt, "naive_p_c": npc,
            "nnt": 1 / abs(rd) if rd else np.inf, "rr": pt / pc}


def h6_scholarship(eff: dict) -> TestResult:
    return TestResult(
        "H6", "Sosyal Destek Bursu okulu bırakma riskini azaltır (kura ile doğal deney)", "Ki-kare, risk farkı",
        float(eff["chi2"]), float(eff["p"]), "risk farkı", float(eff["rd"]), tuple(map(float, eff["ci"])),
        eff["n_t"] + eff["n_c"],
        f"Kuraya giren dar gelirli öğrencilerde ayrılma oranı bursu kazananlarda {tr_pct(eff['p_t'], 1)}, kaybedenlerde "
        f"{tr_pct(eff['p_c'], 1)}: {tr_num(abs(eff['rd']) * 100, 1)} puanlık azalma (%95 GA {tr_num(abs(eff['ci'][1]) * 100, 1)}–"
        f"{tr_num(abs(eff['ci'][0]) * 100, 1)}). Her {tr_num(eff['nnt'], 0)} bursta bir öğrenci okulda kalıyor. Tüm öğrenciler "
        f"üzerinden yapılan saf karşılaştırma ise etkiyi yalnızca {tr_num(abs(eff['naive_rd']) * 100, 1)} puan gösteriyor; çünkü "
        "burs alanların hepsi zaten riskli olan dar gelir grubundan.")


def run_all(students, detail, pairs, fe, fe_clean, schol) -> list[TestResult]:
    res = [h1_department_gpa(students), h2_instructor(fe), h3_inflation(fe_clean, fe), h4_prerequisite(pairs, detail),
           h5_early_slot(detail), h6_scholarship(schol)]
    for r, a in zip(res, holm([r.p_value for r in res])):
        r.p_holm = float(a)
    return res


def year_effects(detail: pd.DataFrame) -> pd.DataFrame:
    """Yıl kuklalarıyla sabit etkiler modeli: her yılın 2016-17'ye göre düzeltilmiş puan farkı (grafik için)."""
    d = detail.reset_index(drop=True)
    groups = [d[c].astype("category").cat.codes.to_numpy() for c in ("student_id", "course_id", "instructor_id")]
    counts = [np.bincount(g).astype(float) for g in groups]
    year = ((d["term_id"].to_numpy() - 1) // 2).astype(int)
    years = np.arange(1, year.max() + 1)
    X = np.column_stack([(year == k).astype(float) for k in years]
                        + [d["attendance_pct"].to_numpy() - 88.0, (d["attempt_no"].to_numpy() > 1).astype(float)])
    y_d = _demean(d["score"].to_numpy(float), groups, counts)
    X_d = np.column_stack([_demean(X[:, j], groups, counts) for j in range(X.shape[1])])
    beta, *_ = np.linalg.lstsq(X_d, y_d, rcond=None)
    e = y_d - X_d @ beta
    sigma2 = e @ e / (len(e) - sum(len(c) for c in counts) - X.shape[1])
    se = np.sqrt(np.diag(sigma2 * np.linalg.inv(X_d.T @ X_d)))
    raw = d.groupby(year)["score"].mean()
    out = pd.DataFrame({"year": np.concatenate([[0], years]), "effect": np.concatenate([[0.0], beta[:len(years)]]),
                        "se": np.concatenate([[0.0], se[:len(years)]])})
    out["raw_diff"] = (raw - raw.iloc[0]).to_numpy()
    out["label"] = [f"{2016 + k}-{str(2017 + k)[2:]}" for k in out["year"]]
    return out
