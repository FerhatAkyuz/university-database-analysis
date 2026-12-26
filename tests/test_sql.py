"""SQL sorguları ve pandas karşılıkları aynı sonucu vermeli."""
import numpy as np
import pytest

from unidb import analysis as A
from unidb.db import queries, read, run_query


def test_catalog_has_15_documented_queries():
    qs = queries()
    assert len(qs) == 15
    assert all(q.question and q.concepts for q in qs)


@pytest.mark.parametrize("q", queries(), ids=lambda q: q.name)
def test_every_query_runs(q, con):
    df, ms = run_query(q, con)
    assert ms < 10_000
    assert len(df) > 0


def test_prerequisite_integrity_is_clean(con):
    q = next(q for q in queries() if q.name == "08_onkosul_butunlugu")
    assert run_query(q, con)[0]["ihlal"].iat[0] == 0


def test_stored_gpa_matches_recomputed(con):
    q = next(q for q in queries() if q.name == "02_gano_dogrulama")
    df = run_query(q, con)[0]
    assert df["ogrenci"].iat[0] == df["tutarli"].iat[0] > 10_000


def test_sql_and_pandas_gpa_identical(con, detail):
    sql = read("SELECT student_id, gpa FROM v_student_gpa", con)
    pd_ = A.student_gpa(detail)
    m = sql.merge(pd_, on="student_id", suffixes=("_sql", "_pd"))
    assert len(m) == len(sql)
    assert np.abs(m["gpa_sql"] - m["gpa_pd"]).max() == 0


def test_sqlite_round_semantics():
    assert A._sqlite_round(2.675) == 2.67      # ikili açılımı 2,67499…
    assert A._sqlite_round(0.125) == 0.13      # tam temsil edilir, yarım yukarı


def test_left_join_keeps_all_students(tables, students):
    assert len(students) == len(tables["students"])
    assert students["student_id"].is_unique
    assert set(students["need"].unique()) <= {0, 1}
