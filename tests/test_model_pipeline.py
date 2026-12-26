import json

from unidb import model as M
from unidb.__main__ import main
from unidb.config import REPORTS


def test_features_have_no_leakage(con):
    df = M.features(con)
    assert "gender" not in M.NUMERIC + M.CATEGORICAL
    assert df["student_id"].is_unique
    # Hedef: 2. dönemden sonra ayrılanlar — 1. yıl içinde ayrılanlar örneklemde olmamalı
    assert (df["exit_semester"].dropna() > 2).all()


def test_model_beats_random(con):
    r = M.run(con)
    for rep in r["reports"]:
        assert rep["roc_auc"] > 0.65
        assert rep["pr_auc"] > 2 * r["rate_test"]
    assert r["importance"].iloc[0]["feature"] in {"gpa_y1", "fails_y1"}


def test_cli_sql_lists_catalog(capsys, con):
    assert main(["sql"]) == 0
    out = capsys.readouterr().out
    assert "15_bolum_birincileri" in out


def test_cli_sql_runs_single_query(capsys, con):
    assert main(["sql", "04", "--limit", "3"]) == 0
    assert "satır" in capsys.readouterr().out


def test_results_json_after_run():
    p = REPORTS / "results.json"
    if not p.exists():
        main(["run", "--no-figures"])
    res = json.loads(p.read_text(encoding="utf-8"))
    assert len(res["tests"]) == 6
    assert res["sql_pandas_gpa_parity"]["max_abs_diff"] == 0
    assert len(res["sql"]) == 15
