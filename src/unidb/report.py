"""results.json'dan okunabilir Markdown rapor (reports/rapor.md)."""
from __future__ import annotations

from .config import REPORTS
from .fmt import tr_num, tr_pct


def _p(p: float) -> str:
    return "< 0,001" if p < 0.001 else tr_num(p, 3)


def write_report(res: dict, sql_meta: list[dict]) -> str:
    c = res["counts"]
    lines = ["# Üniversite Veritabanı Analizi — Sonuç Raporu", "",
             "> Bu rapor `python -m unidb run` ile otomatik üretilir. Veriler simülasyondur; gerçek kişi ve kurumlarla ilgisi yoktur.", "",
             "## 1. Veritabanı", "", "| Tablo | Satır |", "|---|---:|"]
    lines += [f"| `{k}` | {tr_num(v)} |" for k, v in c.items()]
    st = res["status"]
    lines += ["", "Öğrenci durumu: " + " · ".join(f"{k} {tr_num(v)}" for k, v in st.items()),
              f"Ortalama GANO {tr_num(res['mean_gpa'], 2)} · 2016–2018 kohortlarında 6 yılda mezuniyet {tr_pct(res['graduation_6y_2016_2018'], 1)}", "",
              f"SQL görünümü `v_student_gpa` ile pandas hesabı {tr_num(res['sql_pandas_gpa_parity']['students'])} öğrencide karşılaştırıldı; "
              f"en büyük fark {tr_num(res['sql_pandas_gpa_parity']['max_abs_diff'], 3)}.", "",
              "## 2. SQL sorgu kataloğu", ""]
    for q in sql_meta:
        lines += [f"### `{q['name']}.sql`", "", f"**Soru:** {q['question']}  ", f"**Kavramlar:** {q['concepts']}  ",
                  f"**Sonuç:** {tr_num(q['rows'])} satır, {tr_num(q['ms'], 0)} ms", "",
                  q["preview"].to_markdown(index=False, floatfmt=".2f") if len(q["preview"]) else "_(boş sonuç — beklenen)_", ""]
    lines += ["## 3. Hipotez testleri", "", "| # | Hipotez | Test | Etki | p (Holm) | Gerçek değer |", "|---|---|---|---|---|---|"]
    for t in res["tests"]:
        ci = f" [{tr_num(t['effect_ci'][0], 3)}; {tr_num(t['effect_ci'][1], 3)}]" if t["effect_ci"] else ""
        truth = tr_num(t["truth"], 2) if t["truth"] is not None else "—"
        lines.append(f"| {t['id']} | {t['hypothesis']} | {t['test']} | {t['effect_name']} = {tr_num(t['effect'], 3)}{ci} | "
                     f"{_p(t['p_holm'])} | {truth} |")
    lines += [""] + [f"**{t['id']}.** {t['interpretation']}\n" for t in res["tests"]]
    m = res["model"]
    lines += ["## 4. Erken uyarı modeli", "",
              f"Eğitim {tr_num(m['n_train'])} öğrenci (2016–2019), test {tr_num(m['n_test'])} öğrenci (2020–2022), "
              f"test pozitif oranı {tr_pct(m['rate_test'], 1)}.", "",
              "| Model | ROC-AUC | PR-AUC | Brier | En riskli %10: kesinlik | duyarlılık | kaldıraç |", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in m["reports"]:
        b = tr_num(r["brier"], 3) if r.get("brier") is not None else "—"
        lines.append(f"| {r['name']} | {tr_num(r['roc_auc'], 3)} | {tr_num(r['pr_auc'], 3)} | {b} | {tr_pct(r['precision_top10'], 1)} | "
                     f"{tr_pct(r['recall_top10'], 1)} | {tr_num(r['lift_top10'], 2)}× |")
    lines += ["", "Permütasyon önemi (PR-AUC kaybı):", ""]
    lines += [f"- {i['label']}: {tr_num(i['mean'], 4)} ± {tr_num(i['std'], 4)}" for i in m["importance"]]
    text = "\n".join(lines) + "\n"
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "rapor.md").write_text(text, encoding="utf-8")
    return text
