"""Veritabanı erişimi ve SQL dosyalarının çalıştırılması."""
from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import DB_PATH, QUERY_DIR


def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    if not path.exists():
        raise FileNotFoundError(f"{path} yok; önce 'python -m unidb build' çalıştırın.")
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def read(sql: str, con: sqlite3.Connection, params: tuple = ()) -> pd.DataFrame:
    return pd.read_sql_query(sql, con, params=params)


def table(name: str, con: sqlite3.Connection) -> pd.DataFrame:
    return read(f"SELECT * FROM {name}", con)


@dataclass
class Query:
    name: str
    question: str
    concepts: str
    sql: str

    @classmethod
    def load(cls, path: Path) -> Query:
        text = path.read_text(encoding="utf-8")
        question = concepts = ""
        for line in text.splitlines():
            if line.startswith("-- Soru:"):
                question = line.removeprefix("-- Soru:").strip()
            elif line.startswith("-- Kavramlar:"):
                concepts = line.removeprefix("-- Kavramlar:").strip()
        return cls(path.stem, question, concepts, text)


def queries(directory: Path = QUERY_DIR) -> list[Query]:
    return [Query.load(p) for p in sorted(directory.glob("*.sql"))]


def run_query(q: Query, con: sqlite3.Connection) -> tuple[pd.DataFrame, float]:
    t = time.perf_counter()
    df = read(q.sql, con)
    return df, (time.perf_counter() - t) * 1000
