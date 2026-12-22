from types import SimpleNamespace

from app.agent import Agent
from app.tools import tool_specs
from tests.conftest import FakeClient, text_block, tool_block


def response(stop, *blocks):
    return SimpleNamespace(stop_reason=stop, content=list(blocks))


def test_agent_runs_tool_then_answers(runner):
    client = FakeClient([
        response("tool_use", tool_block("query_sales_db", {"sql": "SELECT COUNT(*) FROM deals"})),
        response("end_turn", text_block("There are 220 deals.")),
    ])
    out = Agent(client, tool_specs(), runner).ask("How many deals do we have?")

    assert out["answer"] == "There are 220 deals."
    assert out["intents"] == ["data"]
    assert out["trace"][0]["output"]["rows"][0][0] == 220
    tool_result = client.calls[1]["messages"][-1]["content"][0]
    assert tool_result["type"] == "tool_result" and not tool_result["is_error"]


def test_agent_answers_without_tools(runner):
    client = FakeClient([response("end_turn", text_block("Hi! Ask me about your pipeline."))])
    out = Agent(client, tool_specs(), runner).ask("hello")
    assert out["intents"] == ["general"]
    assert out["trace"] == []


def test_tool_errors_are_sent_back_to_model(runner):
    client = FakeClient([
        response("tool_use", tool_block("query_sales_db", {"sql": "DROP TABLE deals"})),
        response("end_turn", text_block("I can only read data.")),
    ])
    Agent(client, tool_specs(), runner).ask("delete everything")
    tool_result = client.calls[1]["messages"][-1]["content"][0]
    assert tool_result["is_error"] is True
