import pytest

from app.db import UnsafeQuery, run_query, validate


def test_select_works():
    out = run_query("SELECT COUNT(*) AS n FROM deals")
    assert out["columns"] == ["n"]
    assert out["rows"][0][0] == 220


@pytest.mark.parametrize("sql", [
    "DELETE FROM deals",
    "DROP TABLE reps",
    "SELECT 1; DROP TABLE reps",
    "UPDATE deals SET amount = 0",
    "PRAGMA table_info(deals)",
])
def test_unsafe_queries_blocked(sql):
    with pytest.raises(UnsafeQuery):
        validate(sql)


def test_rows_are_capped():
    out = run_query("SELECT * FROM deals")
    assert len(out["rows"]) == 50
    assert out["truncated"] is True
