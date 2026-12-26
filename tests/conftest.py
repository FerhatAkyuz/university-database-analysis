import warnings

import pandas as pd
import pytest

from unidb import analysis as A
from unidb import stats as S
from unidb.config import DATA_DIR, DB_PATH
from unidb.db import connect
from unidb.pipeline import ensure_db


@pytest.fixture(scope="session")
def con():
    ensure_db(DB_PATH)
    c = connect(DB_PATH)
    yield c
    c.close()


@pytest.fixture(scope="session")
def tables(con):
    return A.load(con)


@pytest.fixture(scope="session")
def detail(tables):
    return A.enrollment_detail(tables)


@pytest.fixture(scope="session")
def students(tables, detail):
    return A.student_frame(tables, A.student_gpa(detail))


@pytest.fixture(scope="session")
def fe(detail):
    return S.fixed_effects(detail)


@pytest.fixture(scope="session")
def fe_clean(detail, tables):
    return S.fixed_effects(detail[~detail["course_id"].isin(tables["prerequisites"]["course_id"])])


@pytest.fixture(scope="session")
def leniency():
    return pd.read_csv(DATA_DIR / "hidden_instructor_leniency.csv")


@pytest.fixture(autouse=True)
def _quiet():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=FutureWarning)
        yield
