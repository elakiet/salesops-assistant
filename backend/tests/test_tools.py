import json


def test_search_finds_right_policy(doc_index):
    top = doc_index.search("discount approval above 20 percent", k=1)[0]
    assert top["source"] == "discount_policy.md"


def test_ticket_is_routed_and_saved(runner):
    out = runner.run("create_ticket", {"team": "Revenue Operations", "summary": "Dashboard broken", "priority": "High"})
    assert out["id"].startswith("T-")
    saved = [json.loads(l) for l in runner.tickets_path.read_text().splitlines()]
    assert saved[0]["team"] == "Revenue Operations"


def test_invalid_team_rejected(runner):
    out = runner.run("create_ticket", {"team": "Marketing", "summary": "x", "priority": "Normal"})
    assert "error" in out


def test_unsafe_sql_returns_error_not_exception(runner):
    out = runner.run("query_sales_db", {"sql": "DELETE FROM deals"})
    assert "error" in out
