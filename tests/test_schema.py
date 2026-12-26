"""Şema kısıtları: yanlış veri veritabanına girememeli."""
import sqlite3

import pytest

from unidb.config import SQL_DIR

EXPECTED = {"faculties", "departments", "instructors", "terms", "students", "courses", "curriculum", "prerequisites",
            "classrooms", "sections", "grade_scale", "enrollments", "term_records", "scholarships", "student_scholarships"}


@pytest.fixture()
def mem():
    c = sqlite3.connect(":memory:")
    c.execute("PRAGMA foreign_keys = ON")
    c.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    c.executescript((SQL_DIR / "views.sql").read_text(encoding="utf-8"))
    c.execute("INSERT INTO faculties VALUES (1, 'MUH', 'Mühendislik', 1)")
    c.execute("INSERT INTO departments VALUES (1, 1, 'BIL', 'Bilgisayar', 100, 2000)")
    c.execute("INSERT INTO terms VALUES (1, '2016-2017', 'Güz', '2016-09-19', '2017-01-20')")
    yield c
    c.close()


def test_schema_has_all_tables(mem):
    names = {r[0] for r in mem.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert names == EXPECTED
    views = {r[0] for r in mem.execute("SELECT name FROM sqlite_master WHERE type = 'view'")}
    assert {"v_enrollment_detail", "v_latest_attempt", "v_student_gpa", "v_section_stats"} <= views


def test_foreign_key_rejects_orphan(mem):
    with pytest.raises(sqlite3.IntegrityError):
        mem.execute("INSERT INTO departments VALUES (2, 99, 'X', 'Yok', 10, 2000)")


def test_check_rejects_bad_title(mem):
    with pytest.raises(sqlite3.IntegrityError):
        mem.execute("INSERT INTO instructors VALUES (1, 1, 'Profesör', 'A', 'B', 2010)")


def test_check_status_exit_consistency(mem):
    mem.execute("INSERT INTO instructors VALUES (1, 1, 'Prof. Dr.', 'A', 'B', 2010)")
    q = "INSERT INTO students VALUES (?, ?, 'Ada', 'Yılmaz', 'K', 1998, 'İzmir', 1, 2016, 450, 'orta', 1, ?, ?)"
    mem.execute(q, (1, "2016101001", "mezun", 1))                    # geçerli
    with pytest.raises(sqlite3.IntegrityError):                       # mezun ama çıkış dönemi yok
        mem.execute(q, (2, "2016101002", "mezun", None))
    with pytest.raises(sqlite3.IntegrityError):                       # aktif ama çıkış dönemi var
        mem.execute(q, (3, "2016101003", "aktif", 1))
    with pytest.raises(sqlite3.IntegrityError):                       # giriş puanı aralık dışı
        mem.execute(q.replace("450", "900"), (4, "2016101004", "aktif", None))


def test_database_row_counts(con):
    n = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in EXPECTED}
    assert n["students"] > 10_000
    assert n["enrollments"] > 300_000
    assert n["grade_scale"] == 10
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_letter_grade_matches_scale(con):
    bad = con.execute("""
        SELECT COUNT(*) FROM enrollments e JOIN grade_scale g ON g.letter = e.letter_grade
        WHERE e.letter_grade <> 'DZ' AND e.score < g.min_score""").fetchone()[0]
    assert bad == 0
