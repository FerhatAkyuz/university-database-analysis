"""Yayın kalitesinde grafikler: başlık bulguyu söyler, alt başlık yöntemi, altta kaynak notu."""
from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as MPath
from matplotlib.ticker import FuncFormatter

from .config import FIGURES
from .fmt import tr_num, tr_pct

INK, MUTED, FAINT, GRID = "#16191D", "#6B7280", "#9CA3AF", "#E7E9EE"
BLUE, RED, TEAL, AMBER, VIOLET, SLATE = "#2563EB", "#E11D48", "#0D9488", "#F59E0B", "#7C3AED", "#64748B"
FACULTY_COLORS = {"Mühendislik Fakültesi": BLUE, "Fen-Edebiyat Fakültesi": RED, "İktisadi ve İdari Bilimler Fakültesi": TEAL,
                  "Eğitim Fakültesi": AMBER, "Mimarlık ve Tasarım Fakültesi": VIOLET}
FACULTY_SHORT = {"Mühendislik Fakültesi": "Mühendislik", "Fen-Edebiyat Fakültesi": "Fen-Edebiyat",
                 "İktisadi ve İdari Bilimler Fakültesi": "İİBF", "Eğitim Fakültesi": "Eğitim",
                 "Mimarlık ve Tasarım Fakültesi": "Mimarlık ve Tasarım"}
SOURCE = "Kaynak: simüle edilmiş üniversite veritabanı (14 bin öğrenci, 2016–2025) · Gerçek kişi ve kurumlarla ilgisi yoktur"
DPI = 200


def setup_style() -> None:
    fams = {f.name for f in font_manager.fontManager.ttflist}
    family = next((f for f in ("Inter", "Fira Sans", "DejaVu Sans") if f in fams), "DejaVu Sans")
    mpl.rcParams.update({
        "font.family": family, "font.size": 10.5, "axes.titlesize": 12, "axes.titleweight": "semibold",
        "axes.titlelocation": "left", "axes.titlepad": 10, "axes.labelcolor": MUTED, "axes.edgecolor": GRID,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.7, "axes.axisbelow": True, "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False, "figure.facecolor": "white",
        "savefig.facecolor": "white", "text.color": INK,
    })


def frame(fig, title: str, subtitle: str, top: float = 0.83, source: str = SOURCE) -> None:
    fig.text(0.045, 0.965, title, fontsize=17, fontweight="bold", va="top")
    fig.text(0.045, 0.905, subtitle, fontsize=11, color=MUTED, va="top")
    fig.text(0.045, 0.022, source, fontsize=8.5, color=FAINT, va="bottom")
    fig.subplots_adjust(top=top)


def save(fig, name: str, out: Path = FIGURES) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{name}.png"
    fig.savefig(p, dpi=DPI)
    plt.close(fig)
    return p


def tr_axis(ax, axis="both", digits=1):
    f = FuncFormatter(lambda v, _: tr_num(v, digits if abs(v - round(v)) > 1e-9 else 0).replace("-", "−"))
    if axis in ("x", "both"):
        ax.xaxis.set_major_formatter(f)
    if axis in ("y", "both"):
        ax.yaxis.set_major_formatter(f)


def pct_axis(ax, axis="y", digits=0):
    f = FuncFormatter(lambda v, _: f"%{tr_num(v * 100, digits)}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


# ============================================================================ 00 özet
def summary_card(facts: dict) -> plt.Figure:
    fig = plt.figure(figsize=(12, 4.6))
    fig.text(0.045, 0.9, "Üniversite Veritabanı Analizi", fontsize=24, fontweight="bold", va="top")
    fig.text(0.045, 0.74, f"{tr_num(facts['students'])} öğrenci · {facts['departments']} bölüm · {facts['instructors']} öğretim elemanı · "
             f"{tr_num(facts['enrollments'])} ders kaydı · 15 tablo, 15 SQL sorgusu", fontsize=12.5, color=MUTED, va="top")
    tiles = [
        (f"{tr_num(facts['instructor_sd'], 1)} puan", "Aynı derste hocadan hocaya\nnot cömertliği farkı (std)"),
        (f"+{tr_num(facts['inflation'], 2)}", "Yıllık not enflasyonu\n(puan, düzeltilmiş)"),
        (f"−{tr_num(facts['scholarship_rd'] * 100, 0)} puan", "Sosyal Destek Bursunun okulu\nbırakmaya etkisi (kura deneyi)"),
        (tr_pct(facts["grad_6y"]), "2016–2018 kohortlarının\n6 yılda mezuniyet oranı"),
    ]
    colors = [BLUE, RED, TEAL, AMBER]
    w, gap = 0.215, 0.0133
    for i, (big, small) in enumerate(tiles):
        x = 0.045 + i * (w + gap)
        fig.patches.append(FancyBboxPatch((x, 0.1), w, 0.46, boxstyle="round,pad=0,rounding_size=0.015",
                                          transform=fig.transFigure, facecolor="#F5F6F8", edgecolor="none"))
        fig.patches.append(mpl.patches.Rectangle((x, 0.1), 0.004, 0.46, transform=fig.transFigure, facecolor=colors[i]))
        fig.text(x + 0.022, 0.49, big, fontsize=27, fontweight="bold", color=colors[i], va="top")
        fig.text(x + 0.022, 0.32, small, fontsize=10, color=MUTED, va="top", linespacing=1.45)
    return fig


# ============================================================================ 01 ER diyagramı
ER_TABLES = {
    # ad: (x, y_üst, [(sütun, tür)])   tür: pk, fk, pkfk, ""
    "faculties": (2, 61, [("faculty_id", "pk"), ("code", ""), ("name", ""), ("is_academic", "")]),
    "departments": (2, 47, [("department_id", "pk"), ("faculty_id", "fk"), ("code", ""), ("name", ""), ("annual_quota", "")]),
    "instructors": (2, 31, [("instructor_id", "pk"), ("department_id", "fk"), ("title", ""), ("first_name", ""), ("last_name", "")]),
    "students": (22, 61, [("student_id", "pk"), ("student_no", ""), ("department_id", "fk"), ("advisor_id", "fk"),
                          ("cohort_year", ""), ("entrance_score", ""), ("income_group", ""), ("status", ""), ("exit_term_id", "fk")]),
    "term_records": (22, 26, [("student_id", "pkfk"), ("term_id", "pkfk"), ("ects_earned", ""), ("term_gpa", ""),
                              ("cumulative_gpa", ""), ("standing", "")]),
    "student_scholarships": (42, 61, [("student_id", "pkfk"), ("scholarship_id", "pkfk"), ("start_term_id", "fk"), ("end_term_id", "fk")]),
    "scholarships": (42, 47, [("scholarship_id", "pk"), ("name", ""), ("kind", ""), ("monthly_amount", "")]),
    "enrollments": (42, 33, [("enrollment_id", "pk"), ("student_id", "fk"), ("section_id", "fk"), ("attempt_no", ""),
                             ("attendance_pct", ""), ("score", ""), ("letter_grade", "fk")]),
    "grade_scale": (42, 14, [("letter", "pk"), ("grade_point", ""), ("min_score", ""), ("is_passing", "")]),
    "terms": (62, 61, [("term_id", "pk"), ("academic_year", ""), ("season", ""), ("start_date", "")]),
    "sections": (62, 46, [("section_id", "pk"), ("course_id", "fk"), ("term_id", "fk"), ("instructor_id", "fk"),
                          ("classroom_id", "fk"), ("weekday", ""), ("start_time", "")]),
    "classrooms": (62, 24, [("classroom_id", "pk"), ("building", ""), ("code", ""), ("capacity", ""), ("room_type", "")]),
    "courses": (82, 61, [("course_id", "pk"), ("department_id", "fk"), ("code", ""), ("name", ""), ("category", ""),
                         ("ects", ""), ("season", "")]),
    "curriculum": (82, 42, [("department_id", "pkfk"), ("course_id", "pkfk"), ("semester", "")]),
    "prerequisites": (82, 31, [("course_id", "pkfk"), ("prereq_course_id", "pkfk")]),
}
ER_LINKS = [  # (alt tablo, sütun, üst tablo, sütun)
    ("departments", "faculty_id", "faculties", "faculty_id"), ("instructors", "department_id", "departments", "department_id"),
    ("students", "department_id", "departments", "department_id"), ("students", "advisor_id", "instructors", "instructor_id"),
    ("students", "exit_term_id", "terms", "term_id"), ("term_records", "student_id", "students", "student_id"),
    ("term_records", "term_id", "terms", "term_id"), ("student_scholarships", "student_id", "students", "student_id"),
    ("student_scholarships", "scholarship_id", "scholarships", "scholarship_id"),
    ("enrollments", "student_id", "students", "student_id"), ("enrollments", "section_id", "sections", "section_id"),
    ("enrollments", "letter_grade", "grade_scale", "letter"), ("sections", "term_id", "terms", "term_id"),
    ("sections", "course_id", "courses", "course_id"), ("sections", "instructor_id", "instructors", "instructor_id"),
    ("sections", "classroom_id", "classrooms", "classroom_id"), ("courses", "department_id", "departments", "department_id"),
    ("curriculum", "course_id", "courses", "course_id"), ("prerequisites", "course_id", "courses", "course_id"),
    ("prerequisites", "prereq_course_id", "courses", "course_id"), ("curriculum", "department_id", "departments", "department_id"),
]
ER_GROUP = {"faculties": BLUE, "departments": BLUE, "instructors": BLUE, "students": TEAL, "term_records": TEAL,
            "student_scholarships": AMBER, "scholarships": AMBER, "enrollments": RED, "grade_scale": RED,
            "terms": VIOLET, "sections": VIOLET, "classrooms": VIOLET, "courses": SLATE, "curriculum": SLATE,
            "prerequisites": SLATE}
BOX_W, HEAD_H, ROW_H = 15.5, 2.3, 1.55


def _row_y(table: str, col: str) -> float:
    x, top, cols = ER_TABLES[table]
    i = [c for c, _ in cols].index(col)
    return top - HEAD_H - ROW_H * (i + 0.5)


def er_diagram(counts: dict[str, int]) -> plt.Figure:
    fig = plt.figure(figsize=(16, 11))
    ax = fig.add_axes([0.02, 0.01, 0.96, 0.86])
    ax.set_xlim(0, 100)
    ax.set_ylim(1.5, 63)
    ax.axis("off")
    for name, (x, top, cols) in ER_TABLES.items():
        h = HEAD_H + ROW_H * len(cols)
        color = ER_GROUP[name]
        ax.add_patch(FancyBboxPatch((x, top - h), BOX_W, h, boxstyle="round,pad=0,rounding_size=0.6",
                                    facecolor="white", edgecolor=color, lw=1.4, zorder=3))
        ax.add_patch(FancyBboxPatch((x, top - HEAD_H), BOX_W, HEAD_H, boxstyle="round,pad=0,rounding_size=0.6",
                                    facecolor=color, edgecolor=color, lw=1.4, zorder=4))
        ax.text(x + 0.7, top - HEAD_H / 2, name, color="white", fontsize=10.5, fontweight="bold", va="center", zorder=5)
        ax.text(x + BOX_W - 0.7, top - HEAD_H / 2, tr_num(counts.get(name, 0)), color="white", fontsize=8.5,
                va="center", ha="right", zorder=5, alpha=0.9)
        for i, (c, kind) in enumerate(cols):
            y = top - HEAD_H - ROW_H * (i + 0.5)
            weight = "bold" if "pk" in kind else "normal"
            col = INK if "pk" in kind else (color if kind == "fk" else MUTED)
            style = "italic" if kind == "fk" else "normal"
            ax.text(x + 0.7, y, c, fontsize=9, fontweight=weight, color=col, style=style, va="center", zorder=5)
            tag = {"pk": "PK", "fk": "FK", "pkfk": "PK·FK"}.get(kind, "")
            if tag:
                ax.text(x + BOX_W - 0.7, y, tag, fontsize=7.5, color=FAINT, ha="right", va="center", zorder=5)
    for child, ccol, parent, pcol in ER_LINKS:
        cx, _, _ = ER_TABLES[child]
        px, _, _ = ER_TABLES[parent]
        y1, y2 = _row_y(child, ccol), _row_y(parent, pcol)
        if cx == px:                                   # aynı sütun: soldan dolaş
            x1 = x2 = cx
            c1, c2 = (cx - 1.8, y1), (px - 1.8, y2)
        elif px > cx:
            x1, x2 = cx + BOX_W, px
            dx = (x2 - x1) * 0.5
            c1, c2 = (x1 + dx, y1), (x2 - dx, y2)
        else:
            x1, x2 = cx, px + BOX_W
            dx = (x1 - x2) * 0.5
            c1, c2 = (x1 - dx, y1), (x2 + dx, y2)
        path = MPath([(x1, y1), c1, c2, (x2, y2)], [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4])
        ax.add_patch(PathPatch(path, fill=False, edgecolor="#94A3B8", lw=1.0, alpha=0.85, zorder=1))
        ax.plot([x1], [y1], "o", ms=3.8, color="#64748B", zorder=6)              # çok tarafı
        ax.plot([x2, x2], [y2 - 0.45, y2 + 0.45], color="#64748B", lw=1.6, zorder=6)  # bir tarafı
    legend = [("Örgüt yapısı", BLUE), ("Öğrenci", TEAL), ("Burs", AMBER), ("Not kayıtları", RED),
              ("Ders açma", VIOLET), ("Müfredat", SLATE)]
    for i, (lab, c) in enumerate(legend):
        ax.add_patch(mpl.patches.Rectangle((2 + i * 11, 2.4), 1.2, 1.2, color=c))
        ax.text(3.6 + i * 11, 3.0, lab, fontsize=9.5, va="center", color=MUTED)
    ax.text(98, 3.0, "● çok tarafı   | bir tarafı   ·   kalın: birincil anahtar   ·   italik: yabancı anahtar", fontsize=9, color=MUTED, va="center", ha="right")
    fig.text(0.03, 0.965, "Veritabanı şeması: 15 tablo, 21 yabancı anahtar ilişkisi", fontsize=19, fontweight="bold", va="top")
    fig.text(0.03, 0.918, "Kutuların sağ üstünde satır sayısı · ortak dersler birden çok bölümün müfredatında (curriculum çoka-çok tablosu) · "
             "ön koşul tablosu dersi kendisine bağlar", fontsize=11, color=MUTED, va="top")
    return fig


# ============================================================================ 02 öğrenci akışı
def student_flow(cif: pd.DataFrame, by_faculty: dict[str, pd.DataFrame]) -> plt.Figure:
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 6.3), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.22})
    c = cif.set_index("t")
    ax.stackplot(c.index, c["graduated"], c["enrolled"], c["left"], colors=[TEAL, "#E5E7EB", RED],
                 labels=["Mezun", "Hâlâ kayıtlı", "Ayrıldı / ilişiği kesildi"], alpha=0.95, step="pre")
    for t, label in ((8, "4 yıl"), (10, "5 yıl"), (12, "6 yıl")):
        ax.axvline(t, color="white", lw=1.2)
        ax.text(t - 0.5, 0.975, label, ha="center", va="top", fontsize=9, color="white", fontweight="semibold")
        ax.text(t - 0.5, c.loc[t, "graduated"] - 0.03, tr_pct(c.loc[t, "graduated"]), ha="center", va="top", fontsize=9.5,
                color="white", fontweight="bold")
    ax.text(13.5, 1 - c.loc[14, "left"] / 2, tr_pct(c.loc[14, "left"]), ha="center", fontsize=9.5, color="white", fontweight="bold")
    ax.text(13.5, c.loc[14, "graduated"] - 0.03, tr_pct(c.loc[14, "graduated"]), ha="center", va="top", fontsize=9.5,
            color="white", fontweight="bold")
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 1)
    pct_axis(ax)
    ax.set_xlabel("Kayıttan itibaren geçen dönem")
    ax.set_title("Tüm öğrenciler: rakip riskler (Aalen–Johansen)")
    ax.legend(loc="center left", bbox_to_anchor=(0.0, 0.6), fontsize=9.5, facecolor="#E5E7EB", frameon=False)
    ax.grid(False)
    ends = []
    for fac, d in by_faculty.items():
        dd = d.set_index("t")
        ax2.plot(dd.index, dd["graduated"], color=FACULTY_COLORS[fac], lw=2.3, drawstyle="steps-pre")
        ends.append([dd["graduated"].iloc[-1], fac])
    ends.sort(reverse=True)
    for i in range(1, len(ends)):                      # etiket çakışmasını önle
        ends[i][0] = min(ends[i][0], ends[i - 1][0] - 0.035)
    for y, fac in ends:
        ax2.text(14.2, y, f"{FACULTY_SHORT[fac]} {tr_pct(by_faculty[fac]['graduated'].iloc[-1])}", color=FACULTY_COLORS[fac],
                 fontsize=9.5, va="center", fontweight="semibold")
    ax2.set_xlim(6, 18.2)
    ax2.set_ylim(0, None)
    ax2.set_xticks(range(6, 15, 2))
    pct_axis(ax2)
    ax2.set_xlabel("Kayıttan itibaren geçen dönem")
    ax2.set_title("Fakültelere göre kümülatif mezuniyet")
    ax2.grid(axis="x", visible=False)
    frame(fig, f"Öğrencilerin yalnızca %{tr_num(c.loc[8, 'graduated'] * 100)}'i 4 yılda mezun oluyor; 7 yılın sonunda %{tr_num(c['graduated'].iloc[-1] * 100)}",
          "Ayrılanları 'sansürlü' sayan Kaplan–Meier mezuniyeti abartırdı; burada mezuniyet ve ayrılma birbirinin rakibi · 14. dönemdeki sıçrama azami sürenin dolması",
          top=0.81)
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.12)
    return fig


# ============================================================================ 03 bölümler
def departments(students: pd.DataFrame, rho: float) -> plt.Figure:
    d = students[(students["cohort_year"] <= 2021) & students["gpa"].notna()]
    order = d.groupby("department")["gpa"].median().sort_values().index
    fig, ax = plt.subplots(figsize=(12, 8))
    for i, dep in enumerate(order):
        v = d.loc[d["department"] == dep, "gpa"].to_numpy()
        fac = d.loc[d["department"] == dep, "faculty"].iloc[0]
        q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75])
        lo, hi = np.quantile(v, [0.1, 0.9])
        c = FACULTY_COLORS[fac]
        ax.plot([lo, hi], [i, i], color=c, lw=1.2, alpha=0.5)
        ax.add_patch(FancyBboxPatch((q1, i - 0.3), q3 - q1, 0.6, boxstyle="round,pad=0,rounding_size=0.08",
                                    facecolor=c, alpha=0.22, edgecolor=c, lw=1))
        ax.plot([med, med], [i - 0.3, i + 0.3], color=c, lw=2.6)
        ent = d.loc[d["department"] == dep, "entrance_score"].mean()
        ax.text(4.08, i, tr_num(ent), va="center", fontsize=9, color=MUTED)
    ax.text(4.08, len(order) - 0.2, "giriş\npuanı", fontsize=8.5, color=FAINT, va="bottom")
    ax.set_yticks(range(len(order)), order, color=INK)
    ax.set_xlim(0, 4.35)
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.axvline(2.0, color=INK, lw=0.8, ls="--")
    ax.text(2.02, -0.9, "2,00 mezuniyet sınırı", fontsize=8.5, color=MUTED)
    ax.set_ylim(-1.2, len(order) - 0.3)
    ax.set_xlabel("GANO · kutu: çeyrekler arası aralık, çizgi: %10–%90, kalın: medyan")
    ax.grid(axis="y", visible=False)
    handles = [mpl.patches.Patch(color=c, alpha=0.6, label=FACULTY_SHORT[f]) for f, c in FACULTY_COLORS.items()]
    ax.legend(handles=handles, loc="lower left", ncols=1, fontsize=9)
    frame(fig, "Bölümler arasında GANO farkı var ama küçük; asıl fark bölüm içinde",
          f"2016–2021 kohortları · Bölümün ortalama giriş puanı ile ortalama GANO'su arasındaki sıra korelasyonu ρ = {tr_num(rho, 2)}",
          top=0.86)
    fig.subplots_adjust(left=0.3, right=0.93, bottom=0.12)
    return fig


# ============================================================================ 04 hoca etkisi
def instructor_effects(eff: pd.DataFrame, truth: pd.DataFrame, sd: float, sd_true: float) -> plt.Figure:
    m = eff.merge(truth, on="instructor_id")
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 6.2), gridspec_kw={"wspace": 0.25})
    e = eff.sort_values("effect").reset_index(drop=True)
    se = 8.25 / np.sqrt(e["n"])
    colors = np.where(e["effect"] > 0, TEAL, RED)
    ax.vlines(range(len(e)), e["effect"] - 1.96 * se, e["effect"] + 1.96 * se, color=colors, alpha=0.25, lw=1.2)
    ax.scatter(range(len(e)), e["effect"], c=colors, s=9, zorder=3)
    ax.axhline(0, color=INK, lw=0.8)
    q10, q90 = np.quantile(e["effect"], [0.1, 0.9])
    for q, lab in ((q10, "en katı %10"), (q90, "en cömert %10")):
        ax.axhline(q, color=FAINT, lw=0.8, ls="--")
        ax.text(3 if q > 0 else len(e) - 3, q + (0.35 if q > 0 else -0.35), f"{lab}: {'+' if q > 0 else '−'}{tr_num(abs(q), 1)}",
                fontsize=9, color=MUTED, va="bottom" if q > 0 else "top", ha="left" if q > 0 else "right")
    ax.set_xlabel("Öğretim elemanları (etkiye göre sıralı)")
    ax.set_ylabel("Not cömertliği (puan, ortalamaya göre)")
    ax.set_title(f"{len(e)} öğretim elemanının tahmini etkisi · %95 GA")
    ax.set_xticks([])
    ax.grid(axis="x", visible=False)
    lim = max(abs(m["effect"]).max(), abs(m["leniency"]).max()) * 1.1
    ax2.plot([-lim, lim], [-lim, lim], color=FAINT, ls="--", lw=1)
    ax2.scatter(m["leniency"] - m["leniency"].mean(), m["effect"], s=14, color=BLUE, alpha=0.6, lw=0)
    r = np.corrcoef(m["leniency"], m["effect"])[0, 1]
    ax2.text(-lim * 0.92, lim * 0.8, f"r = {tr_num(r, 2)}\ntahmini std {tr_num(sd, 2)} · gerçek {tr_num(sd_true, 2)}",
             fontsize=10.5, fontweight="semibold", color=BLUE, va="top")
    ax2.set_xlim(-lim, lim)
    ax2.set_ylim(-lim, lim)
    ax2.set_xlabel("Gerçek etki (simülasyon parametresi)")
    ax2.set_ylabel("Veriden tahmin edilen etki")
    ax2.set_title("Yöntem doğrulama: tahmin gerçeği buluyor mu?")
    tr_axis(ax, "y")
    tr_axis(ax2)
    frame(fig, f"Aynı ders, aynı öğrenci: en cömert ve en katı %10'luk hocalar arasında {tr_num(q90 - q10, 1)} puan fark",
          "Öğrenci + ders + hoca sabit etkili model · sağda tahminler simülasyondaki gerçek değerlerle karşılaştırılıyor",
          top=0.82)
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.12)
    return fig


# ============================================================================ 05 enflasyon
def inflation(ye: pd.DataFrame, slope: float, slope_all: float, truth: float) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(12, 6.2))
    x = ye["year"].to_numpy()
    ax.plot(x, ye["raw_diff"], color=FAINT, lw=2, marker="o", ms=5, label="Ham ortalama (yıllar arası fark)")
    ax.fill_between(x, ye["effect"] - 1.96 * ye["se"], ye["effect"] + 1.96 * ye["se"], color=RED, alpha=0.15, lw=0)
    ax.plot(x, ye["effect"], color=RED, lw=2.6, marker="o", ms=6, label="Düzeltilmiş yıl etkisi (%95 GA)")
    ax.plot(x, truth * x, color=INK, lw=1.2, ls="--", label=f"Gerçek eğilim (simülasyon: yılda {tr_num(truth, 2)})")
    ax.text(x[-1] + 0.1, ye["effect"].iloc[-1], f"+{tr_num(ye['effect'].iloc[-1], 1)}", color=RED, fontweight="bold", va="center")
    ax.text(x[-1] + 0.1, ye["raw_diff"].iloc[-1], f"{'+' if ye['raw_diff'].iloc[-1] >= 0 else '−'}{tr_num(abs(ye['raw_diff'].iloc[-1]), 1)}",
            color=MUTED, va="center")
    ax.set_xticks(x, ye["label"])
    ax.set_ylabel("2016-17'ye göre puan farkı")
    ax.axhline(0, color=GRID, lw=1)
    ax.legend(loc="upper left")
    ax.grid(axis="x", visible=False)
    ax.set_xlim(-0.3, x[-1] + 0.7)
    tr_axis(ax, "y")
    frame(fig, f"Not enflasyonu yılda +{tr_num(slope, 2)} puan; ham ortalama bunun yarısını gizliyor",
          f"Öğrenci + ders + hoca sabit, devam ve tekrar kontrollü · ön koşulsuz dersler · tüm derslerle tahmin {tr_num(slope_all, 2)} (yanlı, bkz. README)",
          top=0.83)
    fig.subplots_adjust(left=0.08, right=0.95, bottom=0.12)
    return fig


# ============================================================================ 06 ön koşul
def prerequisite(pairs: pd.DataFrame, naive: float, controlled: float) -> plt.Figure:
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 6.0), sharey=False, gridspec_kw={"wspace": 0.25})
    p = pairs.copy()
    bins = np.arange(30, 101, 5)
    p["bin"] = pd.cut(p["prereq_score"], bins)
    g = p.groupby("bin", observed=True)["score"].agg(["mean", "count", "std"])
    centers = [b.mid for b in g.index]
    ax.scatter(p["prereq_score"].sample(6000, random_state=0), p["score"].sample(6000, random_state=0), s=4, color=FAINT, alpha=0.25, lw=0, rasterized=True)
    ax.plot(centers, g["mean"], color=BLUE, lw=2.5, marker="o", ms=5)
    ax.set_xlabel("Ön koşul dersindeki puan")
    ax.set_ylabel("Sonraki dersteki puan")
    ax.set_title("Ham ilişki: ön koşulda iyi olan sonrakinde de iyi")
    ax.set_xlim(45, 100)
    ax.set_ylim(20, 102)
    bars = [("Saf eğim", naive, FAINT), ("Yetenek kontrollü", controlled, BLUE)]
    ax2.bar([b[0] for b in bars], [10 * b[1] for b in bars], color=[b[2] for b in bars], width=0.55)
    for i, (_, v, _c) in enumerate(bars):
        ax2.text(i, 10 * v + 0.15, f"+{tr_num(10 * v, 1)} puan", ha="center", fontweight="bold", color=INK)
    ax2.annotate("", xy=(1, 10 * controlled + 0.9), xytext=(0, 10 * naive - 0.2),
                 arrowprops={"arrowstyle": "->", "color": MUTED, "lw": 1.2, "connectionstyle": "arc3,rad=-0.25"})
    ax2.text(0.5, 10 * controlled * 0.55, f"%{tr_num((1 - controlled / naive) * 100)}'si\nöğrencinin genel\nyeteneğinden", ha="center",
             va="center", fontsize=9.5, color=MUTED)
    ax2.set_ylabel("Ön koşulda +10 puanın sonraki derse etkisi")
    ax2.set_title("Ayrıştırma: ne kadarı ders, ne kadarı öğrenci?")
    ax2.grid(axis="x", visible=False)
    ax2.set_ylim(0, 10 * naive * 1.25)
    frame(fig, f"Ön koşul dersindeki başarının sonraki derse gerçek katkısı +10 puan başına +{tr_num(10 * controlled, 1)}",
          "Saf ilişkinin büyük kısmı öğrencinin genel yeteneğinden geliyor; yetenek, öğrencinin bu iki ders dışındaki ortalamasıyla ölçüldü",
          top=0.82)
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.14)
    return fig


# ============================================================================ 07 ders saati
def time_slots(detail: pd.DataFrame) -> plt.Figure:
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 5.8), gridspec_kw={"width_ratios": [1.4, 1], "wspace": 0.25})
    slots = ["08:30", "10:30", "13:30", "15:30"]
    data = [detail.loc[detail["start_time"] == s, "attendance_pct"].to_numpy() for s in slots]
    parts = ax.violinplot(data, positions=range(4), widths=0.8, showextrema=False)
    for i, b in enumerate(parts["bodies"]):
        b.set_facecolor(RED if i == 0 else SLATE)
        b.set_alpha(0.35)
    for i, v in enumerate(data):
        q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75])
        ax.plot([i, i], [q1, q3], color=INK, lw=4, solid_capstyle="round")
        ax.plot(i, v.mean(), "o", color="white", mec=INK, ms=7)
        ax.text(i + 0.12, v.mean(), f"ort. %{tr_num(v.mean(), 1)}", fontsize=9.5, va="center", fontweight="semibold")
    ax.axhline(70, color=RED, lw=1, ls="--")
    ax.text(3.45, 71, "%70 devam koşulu", color=RED, fontsize=9, ha="right")
    ax.set_xticks(range(4), slots)
    ax.set_ylabel("Devam oranı (%)")
    ax.set_title("Devam oranının dağılımı")
    ax.set_ylim(30, 101)
    ax.grid(axis="x", visible=False)
    dz = [(detail.loc[detail["start_time"] == s, "letter_grade"] == "DZ").mean() for s in slots]
    ax2.bar(slots, dz, color=[RED, SLATE, SLATE, SLATE], width=0.6)
    for i, v in enumerate(dz):
        ax2.text(i, v + 0.002, tr_pct(v, 1), ha="center", fontweight="bold")
    pct_axis(ax2)
    ax2.set_title("Devamsızlıktan kalma (DZ) oranı")
    ax2.grid(axis="x", visible=False)
    frame(fig, f"08:30 derslerinde devamsızlıktan kalma diğer saatlerin {tr_num(dz[0] / np.mean(dz[1:]), 1)} katı",
          "Şubeler saatlere rastgele atandığı için fark nedensel okunabilir · ortalama devam farkı küçük, ama %70 sınırının altına düşenler artıyor",
          top=0.82)
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.12)
    return fig


# ============================================================================ 08 burs
def scholarship(eff: dict, cif_t: pd.DataFrame, cif_c: pd.DataFrame) -> plt.Figure:
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 6.0), gridspec_kw={"width_ratios": [1, 1.15], "wspace": 0.28})
    groups = [("Saf karşılaştırma\n(tüm öğrenciler)", eff["naive_p_t"], eff["naive_p_c"]),
              ("Kura deneyi\n(yalnızca dar gelirliler)", eff["p_t"], eff["p_c"])]
    w = 0.36
    for i, (_lab, pt, pc) in enumerate(groups):
        ax.bar(i - w / 2, pc, w, color=FAINT, label="Bursu yok" if i == 0 else None)
        ax.bar(i + w / 2, pt, w, color=TEAL, label="Sosyal Destek Bursu" if i == 0 else None)
        ax.text(i - w / 2, pc + 0.008, tr_pct(pc), ha="center", fontsize=10, fontweight="semibold")
        ax.text(i + w / 2, pt + 0.008, tr_pct(pt), ha="center", fontsize=10, fontweight="semibold", color=TEAL)
        ax.text(i, max(pt, pc) + 0.07, f"fark −{tr_num(abs(pt - pc) * 100, 1)} puan", ha="center", fontsize=9.5, color=INK)
    ax.set_xticks([0, 1], [g[0] for g in groups])
    pct_axis(ax)
    ax.set_ylim(0, max(eff["p_c"], eff["naive_p_c"]) + 0.14)
    ax.set_title("Okulu bırakma oranı (2016–2019 kohortları)")
    ax.legend(loc="upper left")
    ax.grid(axis="x", visible=False)
    for d, c, lab in ((cif_c, FAINT, "Kurayı kaybedenler"), (cif_t, TEAL, "Kurayı kazananlar")):
        dd = d.set_index("t")
        ax2.plot(dd.index, dd["left"], color=c, lw=2.6, drawstyle="steps-post", label=lab)
        ax2.text(dd.index[-1] + 0.2, dd["left"].iloc[-1], tr_pct(dd["left"].iloc[-1]), color=c if c != FAINT else MUTED,
                 fontweight="bold", va="center")
    pct_axis(ax2)
    ax2.set_xlim(0, 15.5)
    ax2.set_xlabel("Kayıttan itibaren geçen dönem")
    ax2.set_title("Kümülatif ayrılma: dar gelirli öğrenciler")
    ax2.legend(loc="upper left")
    ax2.grid(axis="x", visible=False)
    frame(fig, f"Sosyal Destek Bursu okulu bırakmayı {tr_num(abs(eff['rd']) * 100, 0)} puan azaltıyor; saf karşılaştırma bunu neredeyse gizliyor",
          "Burs dar gelirliler arasında kurayla dağıtıldığı için kazananlar ve kaybedenler her açıdan benzer: doğal deney · Simpson tipi karıştırıcı etkisi",
          top=0.82)
    fig.subplots_adjust(left=0.07, right=0.95, bottom=0.13)
    return fig


# ============================================================================ 09 erken uyarı
def early_warning(res: dict) -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(12, 5.6), gridspec_kw={"wspace": 0.3})
    colors = [FAINT, BLUE, VIOLET]
    for rep, c in zip(res["reports"], colors):
        fpr, tpr = rep["roc"]
        short = rep["name"].split(":")[0].replace(" (HistGB)", "")
        axes[0].plot(fpr, tpr, color=c, lw=2.2, label=f"{short} · {tr_num(rep['roc_auc'], 3)}")
        rc, pr = rep["pr"]
        axes[1].plot(rc, pr, color=c, lw=2.2, label=f"{short} · {tr_num(rep['pr_auc'], 3)}")
        mp, fr = rep["calibration"]
        if len(mp):
            axes[2].plot(mp, fr, color=c, lw=2, marker="o", ms=4, label=f"{short} · Brier {tr_num(rep['brier'], 3)}")
    axes[0].plot([0, 1], [0, 1], color=FAINT, ls="--", lw=1)
    axes[0].set(xlabel="Yanlış pozitif oranı", ylabel="Duyarlılık")
    axes[0].set_title("ROC (AUC)")
    axes[0].legend(loc="lower right", fontsize=8.5)
    axes[1].axhline(res["rate_test"], color=FAINT, ls="--", lw=1)
    axes[1].text(0.02, res["rate_test"] - 0.012, f"rastgele tahmin: {tr_num(res['rate_test'], 3)}", ha="left", va="top", fontsize=8.5, color=MUTED)
    axes[1].set(xlabel="Duyarlılık", ylabel="Kesinlik")
    axes[1].set_title("Kesinlik–duyarlılık")
    axes[1].legend(loc="upper right", fontsize=8.5)
    axes[2].plot([0, 0.4], [0, 0.4], color=FAINT, ls="--", lw=1)
    axes[2].set(xlabel="Tahmin edilen risk", ylabel="Gerçekleşen ayrılma oranı", xlim=(0, 0.4), ylim=(0, 0.4))
    axes[2].set_title("Kalibrasyon")
    axes[2].legend(loc="upper left", fontsize=8.5)
    dec = FuncFormatter(lambda v, _: tr_num(v, 1))
    dec2 = FuncFormatter(lambda v, _: tr_num(v, 2))
    for a in axes[:2]:
        a.xaxis.set_major_formatter(dec)
        a.yaxis.set_major_formatter(dec)
    axes[2].xaxis.set_major_formatter(dec2)
    axes[2].yaxis.set_major_formatter(dec2)
    axes[2].set_xticks([0, 0.1, 0.2, 0.3, 0.4])
    axes[2].set_yticks([0, 0.1, 0.2, 0.3, 0.4])
    axes[0].set(xlim=(0, 1), ylim=(0, 1.02))
    axes[1].set(xlim=(0, 1), ylim=(0, 0.7))
    base = res["reports"][0]
    frame(fig, "Erken uyarı: makine öğrenmesi, '1. yıl GANO'su düşük olan risklidir' kuralını geçemiyor",
          f"2016–2019 ile eğitim, 2020–2022 kohortlarında test · en riskli %10'luk dilim ayrılanların %{tr_num(base['recall_top10'] * 100)}'ini yakalıyor "
          f"(rastgelenin {tr_num(base['lift_top10'], 1)} katı)", top=0.78)
    fig.subplots_adjust(left=0.06, right=0.98, bottom=0.14)
    return fig


def risk_factors(coefs: pd.Series, labels: dict) -> plt.Figure:
    names = {"num__gpa_y1": "1. yıl GANO", "num__fails_y1": "1. yıl kalınan ders", "num__dz_y1": "1. yıl devamsızlıktan kalınan",
             "num__need": "Sosyal Destek Bursu", "num__merit": "Üstün Başarı Bursu", "num__attendance_y1": "1. yıl devam ortalaması",
             "num__ects_y1": "1. yıl kazanılan AKTS", "num__entrance_score": "Giriş puanı", "num__gpa_change": "Güz → Bahar not değişimi",
             "cat__income_group_düşük": "Gelir: düşük", "cat__income_group_yüksek": "Gelir: yüksek", "cat__income_group_orta": "Gelir: orta"}
    c = coefs[[k for k in names if k in coefs.index]]
    orr = np.exp(c).sort_values()
    fig, ax = plt.subplots(figsize=(12, 6.0))
    colors = [RED if v > 1 else TEAL for v in orr]
    ax.barh([names[k] for k in orr.index], orr - 1, left=1, color=colors, height=0.6)
    for i, v in enumerate(orr):
        ax.text(v + (0.02 if v > 1 else -0.02), i, f"{tr_num(v, 2)}×", va="center", ha="left" if v > 1 else "right", fontsize=9.5)
    ax.axvline(1, color=INK, lw=1)
    ax.set_xscale("log")
    ax.set_xticks([0.5, 0.75, 1, 1.5, 2], ["0,5×", "0,75×", "1×", "1,5×", "2×"])
    ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
    ax.set_xlabel("Risk oranı (odds ratio), 1 standart sapma artış başına · log ölçek")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", colors=INK)
    frame(fig, "Risk sinyalleri: düşük GANO ve kalınan dersler riski artırıyor, burs azaltıyor",
          "Lojistik regresyon katsayıları (standartlaştırılmış) · kırmızı: riski artıran, yeşil: azaltan", top=0.83)
    fig.subplots_adjust(left=0.24, right=0.95, bottom=0.13)
    return fig


# ============================================================================ 11 derslik kullanımı
def schedule_heatmap(sections: pd.DataFrame) -> plt.Figure:
    days = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"]
    slots = ["08:30", "10:30", "13:30", "15:30"]
    piv = sections.pivot_table(index="start_time", columns="weekday", values="section_id", aggfunc="count").reindex(index=slots, columns=days)
    piv = piv / sections["term_id"].nunique()
    fig, ax = plt.subplots(figsize=(12, 5.4))
    ax.imshow(piv.to_numpy(), cmap=mpl.colors.LinearSegmentedColormap.from_list("b", ["#EFF6FF", BLUE]), aspect="auto")
    for i in range(len(slots)):
        for j in range(len(days)):
            v = piv.iat[i, j]
            ax.text(j, i, tr_num(v, 0), ha="center", va="center", fontsize=12, fontweight="semibold",
                    color="white" if v > piv.to_numpy().mean() * 1.1 else INK)
    ax.set_xticks(range(5), days, color=INK)
    ax.set_yticks(range(4), slots, color=INK)
    ax.xaxis.tick_top()
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    frame(fig, "Ders programı yoğunluğu: dönem başına gün × saat şube sayısı",
          "10:30 en kalabalık, 15:30 en boş saat · derslik doluluğu için SQL sorgusu: 06_derslik_doluluk.sql",
          top=0.78)
    fig.subplots_adjust(left=0.08, right=0.97, bottom=0.08)
    return fig
