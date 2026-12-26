"""Üniversite veritabanını üreten simülasyon.

Her öğrenci 2016–2024 arasında bir kohortla bölümüne yerleşir ve dönem dönem ilerler:
  1. Dönemin derslerini seçer: müfredatta o döneme kadar olan, henüz geçmediği, ön koşulları
     sağlanmış ve bu dönem (Güz/Bahar) açılan dersler (tekrarlar dahil, en fazla 8 ders).
  2. Dersler şubelere bölünür; her şubeye bir hoca, derslik, gün ve saat atanır.
  3. Devam oranı ve not, gizli yetenek / motivasyon, dersin zorluğu, hocanın cömertliği,
     ders saati, çalışma durumu ve ön koşul dersindeki özgül başarıdan üretilir (config.TRUTH).
  4. Dönem sonunda YANO/GANO hesaplanır; öğrenci mezun olabilir, bırakabilir ya da azami
     süreyi aşarsa ilişiği kesilir.

Üretim tohumlanmıştır (SEED): aynı kod her çalıştırmada birebir aynı veritabanını üretir.
"""
from __future__ import annotations

import math
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import catalog as C
from .config import (
    ATTENDANCE_MIN,
    COMMON_SECTION_CAP,
    DB_PATH,
    FIRST_YEAR,
    LAST_COHORT,
    MAX_COURSES_PER_TERM,
    MAX_SEMESTERS,
    N_TERMS,
    SECTION_CAP,
    SEED,
    SQL_DIR,
    TRUTH,
)

LETTERS = [(g[0], g[1], g[2], g[3]) for g in C.GRADE_SCALE if g[0] != "DZ"]
GRADE_POINT = {g[0]: g[1] for g in C.GRADE_SCALE}
PASSING = {g[0]: bool(g[3]) for g in C.GRADE_SCALE}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV",
         "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII"]


def letter_for(score: float) -> str:
    for letter, _, lo, _ in LETTERS:
        if score >= lo:
            return letter
    return "FF"


# =============================================================================== referans tablolar
@dataclass
class Reference:
    faculties: pd.DataFrame
    departments: pd.DataFrame
    instructors: pd.DataFrame
    terms: pd.DataFrame
    courses: pd.DataFrame
    curriculum: pd.DataFrame
    prerequisites: pd.DataFrame
    classrooms: pd.DataFrame
    grade_scale: pd.DataFrame
    scholarships: pd.DataFrame
    # simülasyonun gizli parametreleri (veritabanına yazılmaz)
    course_difficulty: dict[int, float] = field(default_factory=dict)
    instructor_leniency: dict[int, float] = field(default_factory=dict)
    course_pool: dict[int, list[int]] = field(default_factory=dict)


def _person(rng, gender: str) -> tuple[str, str]:
    first = rng.choice(C.FEMALE if gender == "K" else C.MALE)
    return str(first), str(rng.choice(C.SURNAMES))


def build_reference(rng: np.random.Generator) -> Reference:
    fac_rows = [(i + 1, code, name, acad) for i, (code, name, acad) in enumerate(C.FACULTIES)]
    faculties = pd.DataFrame(fac_rows, columns=["faculty_id", "code", "name", "is_academic"])
    fac_id = dict(zip(faculties["code"], faculties["faculty_id"]))

    dep_rows, dep_meta = [], {}
    for i, (code, (fac, name, quota, founded, *_)) in enumerate(C.DEPARTMENTS.items()):
        dep_rows.append((i + 1, fac_id[fac], code, name, quota, founded))
        dep_meta[code] = i + 1
    departments = pd.DataFrame(dep_rows, columns=["department_id", "faculty_id", "code", "name", "annual_quota", "founded_year"])

    # Hocalar: bölüm büyüklüğüyle orantılı; ortak ders birimlerinde daha kalabalık
    ins_rows, leniency, dept_instructors = [], {}, defaultdict(list)
    iid = 1
    titles, probs = zip(*C.TITLES)
    for code, did in dep_meta.items():
        quota = C.DEPARTMENTS[code][2]
        n = {"TDL": 7, "AIT": 7, "YDL": 16}.get(code, max(9, quota // 7 + int(rng.integers(0, 4))))
        for _ in range(n):
            g = "K" if rng.random() < 0.42 else "E"
            first, last = _person(rng, g)
            title = str(rng.choice(titles, p=np.array(probs) / sum(probs)))
            hire = int(np.clip(2024 - rng.gamma(3.0, 5.0), 1985, 2023))
            ins_rows.append((iid, did, title, first, last, hire))
            leniency[iid] = float(rng.normal(0, TRUTH["instructor_sd"]))
            dept_instructors[did].append(iid)
            iid += 1
    instructors = pd.DataFrame(ins_rows, columns=["instructor_id", "department_id", "title", "first_name", "last_name", "hire_year"])

    term_rows = []
    for k in range(N_TERMS):
        y = FIRST_YEAR + k // 2
        if k % 2 == 0:
            term_rows.append((k + 1, f"{y}-{y + 1}", "Güz", f"{y}-09-25", f"{y + 1}-01-20"))
        else:
            term_rows.append((k + 1, f"{y}-{y + 1}", "Bahar", f"{y + 1}-02-17", f"{y + 1}-06-13"))
    terms = pd.DataFrame(term_rows, columns=["term_id", "academic_year", "season", "start_date", "end_date"])

    # Dersler ve müfredat
    course_rows, curr_rows, prereq_rows = [], [], []
    difficulty, pool = {}, {}
    cid = 1
    common_ids = {}
    for code, (name, unit, sem, ects) in C.COMMON_COURSES.items():
        did = dep_meta[unit]
        course_rows.append((cid, did, code, name, "ortak", ects, "Güz" if sem % 2 else "Bahar"))
        difficulty[cid] = C.DEPARTMENTS[unit][6] + float(rng.normal(0, 1.0))
        pool[cid] = dept_instructors[did]
        common_ids[code] = cid
        cid += 1
    prereq_rows.append((common_ids["YDL102"], common_ids["YDL101"]))

    for code, did in dep_meta.items():
        if C.DEPARTMENTS[code][2] == 0:
            continue
        diff = C.DEPARTMENTS[code][6]
        core = list(C.CORE_COURSES[code])
        core_ids, elective_no, bitirme_ids = [], 0, []
        seq = defaultdict(int)
        for sem, slots in C.LAYOUT.items():
            season = "Güz" if sem % 2 else "Bahar"
            year = (sem + 1) // 2
            for slot in slots:
                if slot.startswith("o:"):
                    curr_rows.append((did, common_ids[slot[2:]], sem))
                    continue
                seq[year] += 1
                ccode = f"{code}{year}{seq[year]:02d}"
                if slot == "z":
                    name, cat, ects = core.pop(0), "zorunlu", 6
                    d = diff + float(rng.normal(0, 3.0))
                elif slot == "s":
                    name, cat, ects = f"Bölüm Seçmeli {ROMAN[elective_no]}", "seçmeli", 6
                    elective_no += 1
                    d = 0.4 * diff - 2.0 + float(rng.normal(0, 2.5))
                else:
                    name, cat, ects = f"Bitirme Çalışması {ROMAN[len(bitirme_ids)]}", "bitirme", 6
                    d = -6.0 + float(rng.normal(0, 1.5))
                course_rows.append((cid, did, ccode, name, cat, ects, season))
                curr_rows.append((did, cid, sem))
                difficulty[cid] = d
                k = int(rng.integers(2, 4))
                pool[cid] = [int(x) for x in rng.choice(dept_instructors[did], size=min(k, len(dept_instructors[did])), replace=False)]
                if cat == "zorunlu":
                    core_ids.append(cid)
                elif cat == "bitirme":
                    bitirme_ids.append(cid)
                cid += 1
        for i in range(2, len(core_ids)):
            prereq_rows.append((core_ids[i], core_ids[i - 2]))
        prereq_rows.append((bitirme_ids[1], bitirme_ids[0]))

    courses = pd.DataFrame(course_rows, columns=["course_id", "department_id", "code", "name", "category", "ects", "season"])
    curriculum = pd.DataFrame(curr_rows, columns=["department_id", "course_id", "semester"])
    prerequisites = pd.DataFrame(prereq_rows, columns=["course_id", "prereq_course_id"])

    room_rows, rid = [], 1
    for building, (rtype, n, (lo, hi)) in C.BUILDINGS.items():
        prefix = "".join(w[0] for w in building.split()).upper()
        for k in range(n):
            room_rows.append((rid, building, f"{prefix}-{100 + k + 1}", int(rng.integers(lo, hi + 1)), rtype))
            rid += 1
    classrooms = pd.DataFrame(room_rows, columns=["classroom_id", "building", "code", "capacity", "room_type"])
    grade_scale = pd.DataFrame(C.GRADE_SCALE, columns=["letter", "grade_point", "min_score", "is_passing", "description"])
    scholarships = pd.DataFrame(C.SCHOLARSHIPS, columns=["scholarship_id", "name", "kind", "monthly_amount"])
    return Reference(faculties, departments, instructors, terms, courses, curriculum, prerequisites, classrooms,
                     grade_scale, scholarships, difficulty, leniency, pool)


# =============================================================================== öğrenciler
@dataclass
class Student:
    sid: int
    did: int
    cohort: int
    start_term: int
    ability: float
    motivation: float
    working: bool
    semester_no: int = 0
    passed: set = field(default_factory=set)
    latest: dict = field(default_factory=dict)      # course_id → (grade_point, ects, noise)
    attempts: dict = field(default_factory=lambda: defaultdict(int))
    status: str = "aktif"
    exit_term: int | None = None


def build_students(ref: Reference, rng: np.random.Generator):
    rows, students, schol_rows = [], [], []
    sid = 1
    dept_codes = dict(zip(ref.departments["department_id"], ref.departments["code"]))
    advisors = ref.instructors.groupby("department_id")["instructor_id"].apply(list).to_dict()
    cities, city_p = zip(*C.CITIES.items())
    city_p = np.array(city_p) / sum(city_p)
    for cohort in range(FIRST_YEAR, LAST_COHORT + 1):
        start_term = 2 * (cohort - FIRST_YEAR) + 1
        for did, code in dept_codes.items():
            _, _, quota, _, mu, sd, _ = C.DEPARTMENTS[code]
            if quota == 0:
                continue
            n = int(round(quota * rng.normal(1.0, 0.04)))
            income = rng.choice(["düşük", "orta", "yüksek"], size=n, p=[0.3, 0.5, 0.2])
            score = np.clip(rng.normal(mu, sd, n) - 8 * (income == "düşük") + 5 * (income == "yüksek"), 180, 559)
            # Yetenek, yerleştirme puanıyla ilişkili ama ondan ibaret değil. Puanın etkisi büyük ölçüde
            # bölüm içi sıradan gelir (aynı sınıftaki akranlara göre); bölümler arası fark daha sınırlı.
            z = 0.35 * (score - 430) / 50 + 0.65 * (score - score.mean()) / max(score.std(), 1e-9)
            ability = 0.6 * z + 0.8 * rng.normal(0, 1, n)
            motivation = 0.3 * ability + 0.95 * rng.normal(0, 1, n)
            merit_cut = np.quantile(score, 1 - TRUTH["merit_share"])
            for k in range(n):
                g = "K" if rng.random() < 0.5 else "E"
                first, last = _person(rng, g)
                inc = str(income[k])
                need = inc == "düşük" and rng.random() < TRUTH["need_lottery_share"]
                if inc == "düşük":
                    working = (not need) and rng.random() < TRUTH["work_prob_low_income"]
                elif inc == "orta":
                    working = rng.random() < TRUTH["work_prob_mid_income"]
                else:
                    working = False
                st = Student(sid, did, cohort, start_term, float(ability[k]), float(motivation[k]), bool(working))
                students.append(st)
                rows.append({
                    "student_id": sid, "student_no": f"{cohort}{did:02d}{k + 1:03d}", "first_name": first, "last_name": last,
                    "gender": g, "birth_year": int(cohort - 18 - (rng.random() < 0.25)), "hometown": str(rng.choice(cities, p=city_p)),
                    "department_id": did, "cohort_year": cohort, "entrance_score": round(float(score[k]), 3),
                    "income_group": inc, "advisor_id": int(rng.choice(advisors[did])),
                })
                if score[k] >= merit_cut:
                    schol_rows.append([sid, 1, start_term, None])
                if need:
                    schol_rows.append([sid, 2, start_term, None])
                sid += 1
    return pd.DataFrame(rows), students, schol_rows


# =============================================================================== dönem simülasyonu
def simulate(ref: Reference, rng: np.random.Generator):
    student_df, students, schol_rows = build_students(ref, rng)
    courses = ref.courses.set_index("course_id")
    season_of = courses["season"].to_dict()
    ects_of = courses["ects"].to_dict()
    curriculum = defaultdict(list)                         # bölüm → [(dönem, ders)]
    for r in ref.curriculum.itertuples():
        curriculum[r.department_id].append((r.semester, r.course_id))
    for did in curriculum:
        curriculum[did].sort()
    required = {did: {c for _, c in lst} for did, lst in curriculum.items()}
    prereqs = ref.prerequisites.groupby("course_id")["prereq_course_id"].apply(list).to_dict()
    rooms = ref.classrooms.sort_values("capacity")
    room_caps = rooms["capacity"].to_numpy()
    room_ids = rooms["classroom_id"].to_numpy()
    terms = ref.terms.set_index("term_id")

    section_rows, enroll_rows, record_rows = [], [], []
    sec_id, enr_id = 1, 1
    for term_id in range(1, N_TERMS + 1):
        season = terms.loc[term_id, "season"]
        year = FIRST_YEAR + (term_id - 1) // 2
        requests = defaultdict(list)                       # ders → [öğrenci]
        active = [s for s in students if s.status == "aktif" and s.start_term <= term_id]
        for st in active:
            st.semester_no += 1
            k = min(st.semester_no, 8)
            picks = []
            for sem, cid in curriculum[st.did]:
                if sem > k or cid in st.passed or season_of[cid] != season:
                    continue
                if any(p not in st.passed for p in prereqs.get(cid, [])):
                    continue
                picks.append(cid)
                if len(picks) == MAX_COURSES_PER_TERM:
                    break
            for cid in picks:
                requests[cid].append(st)

        term_results = defaultdict(list)                   # öğrenci → [(gp, ects, passed)]
        for cid, roster in requests.items():
            order = rng.permutation(len(roster))
            cap = COMMON_SECTION_CAP if courses.loc[cid, "category"] == "ortak" else SECTION_CAP
            n_sec = math.ceil(len(roster) / cap)
            for j in range(n_sec):
                members = [roster[i] for i in order[j::n_sec]]
                ins = int(rng.choice(ref.course_pool[cid]))
                # Kapasitesi yeterli derslikler arasından, çok büyük olmayanlardan rastgele seçim
                ok = np.flatnonzero((room_caps >= len(members)) & (room_caps <= max(2.2 * len(members), 40)))
                if len(ok) == 0:
                    ok = np.flatnonzero(room_caps >= len(members))
                room = int(room_ids[rng.choice(ok)] if len(ok) else room_ids[-1])
                slot = str(rng.choice(C.SECTION_TIMES, p=C.SECTION_TIME_WEIGHTS))
                day = str(rng.choice(C.WEEKDAYS))
                section_rows.append((sec_id, cid, term_id, j + 1, ins, room, day, slot))
                m = len(members)
                ab = np.array([s.ability for s in members])
                mot = np.array([s.motivation for s in members])
                work = np.array([s.working for s in members], dtype=float)
                late_sem = np.array([s.semester_no >= 5 for s in members], dtype=float)
                att = np.clip(89 + 5 * mot + TRUTH["working_attendance"] * work
                              + TRUTH["early_slot_attendance"] * (slot == "08:30") + 3 * late_sem
                              + rng.normal(0, 6.5, m), 5, 100)
                noise = rng.normal(0, TRUTH["noise_sd"], m)
                transfer = np.zeros(m)
                for i, s in enumerate(members):
                    for p in prereqs.get(cid, []):
                        if p in s.latest:
                            transfer[i] += TRUTH["prereq_transfer"] * s.latest[p][2]
                attempts = np.array([s.attempts[cid] + 1 for s in members])
                score = (TRUTH["base_score"] + TRUTH["ability_points"] * ab + TRUTH["motivation_points"] * mot
                         - ref.course_difficulty[cid] + ref.instructor_leniency[ins]
                         + TRUTH["attendance_slope"] * (att - 89) + TRUTH["inflation_per_year"] * (year - FIRST_YEAR)
                         + transfer + TRUTH["retake_bonus"] * (attempts > 1) + noise)
                score = np.clip(score, 0, 100)
                mid = np.clip(score + rng.normal(0, 6, m), 0, 100)
                final = np.clip((score - 0.4 * mid) / 0.6, 0, 100)
                score = np.round(0.4 * mid + 0.6 * final, 1)
                for i, s in enumerate(members):
                    letter = "DZ" if att[i] < ATTENDANCE_MIN else letter_for(score[i])
                    s.attempts[cid] += 1
                    gp, ects = GRADE_POINT[letter], ects_of[cid]
                    s.latest[cid] = (gp, ects, float(noise[i]))
                    if PASSING[letter]:
                        s.passed.add(cid)
                    term_results[s.sid].append((gp, ects, PASSING[letter]))
                    enroll_rows.append((enr_id, s.sid, sec_id, int(attempts[i]), round(float(att[i]), 1),
                                        round(float(mid[i]), 1), round(float(final[i]), 1), float(score[i]), letter))
                    enr_id += 1
                sec_id += 1

        # dönem sonu: YANO / GANO, akademik durum, mezuniyet, terk
        for st in active:
            res = term_results.get(st.sid)
            if not res:
                continue
            ects_att = sum(e for _, e, _ in res)
            ects_earned = sum(e for _, e, p in res if p)
            term_gpa = sum(g * e for g, e, _ in res) / ects_att
            tot_e = sum(e for _, e, _ in st.latest.values())
            gano = sum(g * e for g, e, _ in st.latest.values()) / tot_e
            if gano < 1.80 and st.semester_no >= 2:
                standing = "sınamalı"
            elif term_gpa >= 3.50 and gano >= 3.0 and all(p for *_, p in res):
                standing = "yüksek onur"
            elif term_gpa >= 3.00 and gano >= 2.5 and all(p for *_, p in res):
                standing = "onur"
            else:
                standing = "normal"
            record_rows.append((st.sid, term_id, st.semester_no, ects_att, ects_earned, round(term_gpa, 2),
                                round(gano, 2), standing))
            if required[st.did] <= st.passed:
                st.status, st.exit_term = "mezun", term_id
                continue
            logit = (TRUTH["dropout_base"] + TRUTH["dropout_gpa"] * max(0.0, 2.0 - gano)
                     + TRUTH["dropout_first_year"] * (st.semester_no <= 2) + TRUTH["dropout_working"] * st.working
                     + TRUTH["dropout_probation"] * (standing == "sınamalı"))
            if rng.random() < 1 / (1 + math.exp(-logit)):
                st.status, st.exit_term = "ayrıldı", term_id
            elif st.semester_no >= MAX_SEMESTERS:
                st.status, st.exit_term = "ilişiği kesildi", term_id

    status = {s.sid: (s.status, s.exit_term) for s in students}
    student_df["status"] = student_df["student_id"].map(lambda i: status[i][0])
    student_df["exit_term_id"] = student_df["student_id"].map(lambda i: status[i][1]).astype("Int64")
    for row in schol_rows:
        row[3] = status[row[0]][1]
    hidden = pd.DataFrame([{"student_id": s.sid, "ability": s.ability, "motivation": s.motivation, "working": s.working}
                           for s in students])
    return {
        "students": student_df,
        "sections": pd.DataFrame(section_rows, columns=["section_id", "course_id", "term_id", "section_no", "instructor_id",
                                                        "classroom_id", "weekday", "start_time"]),
        "enrollments": pd.DataFrame(enroll_rows, columns=["enrollment_id", "student_id", "section_id", "attempt_no",
                                                          "attendance_pct", "midterm", "final_exam", "score", "letter_grade"]),
        "term_records": pd.DataFrame(record_rows, columns=["student_id", "term_id", "semester_no", "ects_attempted",
                                                           "ects_earned", "term_gpa", "cumulative_gpa", "standing"]),
        "student_scholarships": pd.DataFrame(schol_rows, columns=["student_id", "scholarship_id", "start_term_id", "end_term_id"]).astype(
            {"end_term_id": "Int64"}),
        "hidden": hidden,
    }


# =============================================================================== yazma
TABLE_ORDER = ["faculties", "departments", "instructors", "terms", "students", "courses", "curriculum", "prerequisites",
               "classrooms", "sections", "grade_scale", "enrollments", "term_records", "scholarships", "student_scholarships"]


def write_database(ref: Reference, sim: dict, path: Path = DB_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    tables = {**{k: getattr(ref, k) for k in ("faculties", "departments", "instructors", "terms", "courses", "curriculum",
                                                "prerequisites", "classrooms", "grade_scale", "scholarships")},
              **{k: sim[k] for k in ("students", "sections", "enrollments", "term_records", "student_scholarships")}}
    with con:
        for name in TABLE_ORDER:
            df = tables[name]
            cols = list(df.columns)
            rows = [tuple(None if pd.isna(v) else (int(v) if isinstance(v, (np.integer,)) else v) for v in r)
                    for r in df.itertuples(index=False, name=None)]
            con.executemany(f"INSERT INTO {name} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", rows)
    con.executescript((SQL_DIR / "views.sql").read_text(encoding="utf-8"))
    con.execute("ANALYZE")
    con.commit()
    con.close()
    return path


def build(path: Path = DB_PATH, seed: int = SEED) -> tuple[Path, pd.DataFrame]:
    """Veritabanını üretir; gizli öğrenci parametrelerini (yetenek, çalışma) ayrıca döndürür."""
    rng = np.random.default_rng(seed)
    ref = build_reference(rng)
    sim = simulate(ref, rng)
    write_database(ref, sim, path)
    hidden = sim["hidden"]
    hidden_path = path.with_name("hidden_truth.csv")
    hidden.to_csv(hidden_path, index=False)
    lenient = pd.DataFrame({"instructor_id": list(ref.instructor_leniency), "leniency": list(ref.instructor_leniency.values())})
    lenient.to_csv(path.with_name("hidden_instructor_leniency.csv"), index=False)
    return path, hidden
