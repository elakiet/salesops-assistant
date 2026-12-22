import re
import sqlite3

from .config import DB_PATH, MAX_ROWS

BLOCKED = re.compile(r"\b(insert|update|delete|drop|alter|create|replace|attach|pragma|vacuum)\b", re.I)


class UnsafeQuery(ValueError):
    pass


def validate(sql: str) -> str:
    sql = sql.strip().rstrip(";").strip()
    if ";" in sql:
        raise UnsafeQuery("Only one statement is allowed.")
    if not re.match(r"^(select|with)\b", sql, re.I):
        raise UnsafeQuery("Only SELECT queries are allowed.")
    if BLOCKED.search(sql):
        raise UnsafeQuery("Query contains a write or admin keyword.")
    return sql


def run_query(sql: str, db_path=DB_PATH) -> dict:
    sql = validate(sql)
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchmany(MAX_ROWS + 1)
    finally:
        con.close()
    return {
        "columns": cols,
        "rows": [list(r) for r in rows[:MAX_ROWS]],
        "truncated": len(rows) > MAX_ROWS,
    }


def schema(db_path=DB_PATH) -> str:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        tables = con.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall()
    finally:
        con.close()
    return "\n".join(sql for _, sql in tables)
