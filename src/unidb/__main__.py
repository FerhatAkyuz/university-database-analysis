"""Komut satırı: python -m unidb {build,sql,run,summary}"""
from __future__ import annotations

import argparse
import json
import sys

from .config import DB_PATH, REPORTS, SEED
from .fmt import tr_num, tr_pct


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="unidb", description="Üniversite veritabanı: üretim, SQL sorguları ve analiz")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="SQLite veritabanını şemadan kur ve simüle veriyle doldur")
    b.add_argument("--seed", type=int, default=SEED)
    q = sub.add_parser("sql", help="SQL sorgu kataloğunu listele veya bir sorguyu çalıştır")
    q.add_argument("name", nargs="?", help="sorgu adı ya da numarası (ör. 04)")
    q.add_argument("--limit", type=int, default=15)
    r = sub.add_parser("run", help="tüm analiz: sorgular, istatistik, model, grafikler, rapor")
    r.add_argument("--no-figures", action="store_true")
    sub.add_parser("summary", help="son çalıştırmanın özetini yazdır")
    a = ap.parse_args(argv)

    if a.cmd == "build":
        from .generate import build
        build(DB_PATH, seed=a.seed)
        print(f"✓ {DB_PATH} oluşturuldu (seed={a.seed})")
    elif a.cmd == "sql":
        from .db import connect, queries, run_query
        qs = queries()
        if not a.name:
            for x in qs:
                print(f"{x.name:<28} {x.question}")
            return 0
        match = [x for x in qs if x.name.startswith(a.name) or x.name == a.name]
        if not match:
            print(f"'{a.name}' bulunamadı", file=sys.stderr)
            return 1
        x = match[0]
        df, ms = run_query(x, connect())
        print(f"{x.question}\n[{x.concepts}] · {tr_num(len(df))} satır · {tr_num(ms, 0)} ms\n")
        print(df.head(a.limit).to_string(index=False))
    elif a.cmd == "run":
        from .pipeline import run
        run(with_figures=not a.no_figures)
        print(f"✓ rapor: {REPORTS / 'rapor.md'}")
        _summary()
    else:
        _summary()
    return 0


def _summary() -> None:
    p = REPORTS / "results.json"
    if not p.exists():
        print("Önce 'python -m unidb run' çalıştırın.", file=sys.stderr)
        return
    res = json.loads(p.read_text(encoding="utf-8"))
    print(f"\nÖğrenci {tr_num(res['counts']['students'])} · ders kaydı {tr_num(res['counts']['enrollments'])} · "
          f"ortalama GANO {tr_num(res['mean_gpa'], 2)} · 6 yılda mezuniyet {tr_pct(res['graduation_6y_2016_2018'], 1)}")
    for t in res["tests"]:
        print(f"  {t['id']}  {t['effect_name']} = {tr_num(t['effect'], 3):>8}   {t['hypothesis']}")
    best = max(res["model"]["reports"], key=lambda r: r["pr_auc"])
    print(f"  Erken uyarı: en iyi PR-AUC {tr_num(best['pr_auc'], 3)} ({best['name']})")


if __name__ == "__main__":
    raise SystemExit(main())
