"""Yollar ve simülasyonun "gerçek" parametreleri.

TRUTH sözlüğündeki değerler veriyi üreten mekanizmadır. Analizler bu değerleri bilmeden
veriden tahmin eder; testler tahminlerin gerçeğe yakın olduğunu doğrular. Böylece kullanılan
yöntemlerin (karma model, doğal deney, trend testi) işe yarayıp yaramadığı ölçülebilir.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql"
QUERY_DIR = SQL_DIR / "queries"
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "university.db"
FIGURES = ROOT / "figures"
REPORTS = ROOT / "reports"

SEED = 2016
FIRST_YEAR, LAST_COHORT = 2016, 2024      # 2016-2017 Güz … 2024-2025 Bahar = 18 dönem
N_TERMS = 18
SECTION_CAP = 60
COMMON_SECTION_CAP = 90
MAX_COURSES_PER_TERM = 8
MAX_SEMESTERS = 14                         # 7 yıl azami öğrenim süresi
ATTENDANCE_MIN = 70.0                      # altında not DZ (devamsız)

TRUTH = {
    "base_score": 73.0,
    "ability_points": 10.5,        # 1 std yetenek → +10,5 puan
    "motivation_points": 3.0,
    "noise_sd": 8.5,               # dersle sınırlı, öğrenciye özgü rastgelelik
    "instructor_sd": 3.5,          # hocanın not verme cömertliği (std, puan)
    "attendance_slope": 0.30,      # devamda +1 puan → nota +0,30
    "early_slot_attendance": -6.0, # 08:30 dersinde devam farkı (puan)
    "working_attendance": -11.0,   # çalışan öğrencinin devam farkı
    "prereq_transfer": 0.30,       # ön koşul dersindeki "özgül" başarının sonraki derse aktarımı
    "retake_bonus": 4.0,
    "inflation_per_year": 0.40,    # yıllık not enflasyonu (puan)
    "work_prob_low_income": 0.70,  # burssuz dar gelirli öğrencinin çalışma olasılığı
    "work_prob_mid_income": 0.15,
    "need_lottery_share": 0.45,    # dar gelirlilerde Sosyal Destek Bursu kurası
    "merit_share": 0.08,           # bölüm-kohort içinde en yüksek puanlı %8'e başarı bursu
    "dropout_base": -5.4,          # dönemlik terk lojiti
    "dropout_gpa": 1.5,            # GANO 2,00'nin her 1 puan altı → lojite +1,5
    "dropout_first_year": 0.7,
    "dropout_working": 0.9,        # çalışmanın terk lojitine etkisi (bursun tek etki kanalı)
    "dropout_probation": 0.5,
}
