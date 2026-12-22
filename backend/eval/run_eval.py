"""Scores the assistant on tool choice and answer correctness. Needs ANTHROPIC_API_KEY."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import run_query  # noqa: E402
from app.main import get_agent  # noqa: E402


def expected_value(case):
    if "check_sql" in case:
        return str(run_query(case["check_sql"])["rows"][0][0])
    return case["expect"]


def main():
    cases = json.loads((Path(__file__).parent / "questions.json").read_text())
    agent = get_agent()
    tool_ok = answer_ok = 0
    for case in cases:
        out = agent.ask(case["question"])
        tools_used = [t["tool"] for t in out["trace"]]
        exp = expected_value(case)
        haystack = out["answer"] + json.dumps([t["output"] for t in out["trace"]], default=str)
        t_ok = case["tool"] in tools_used
        a_ok = exp.lower() in haystack.lower()
        tool_ok += t_ok
        answer_ok += a_ok
        print(f"[{'PASS' if t_ok and a_ok else 'FAIL'}] {case['question']}\n   tools={tools_used} expected={exp!r} latency={out['latency_ms']}ms")
    n = len(cases)
    print(f"\nTool choice accuracy: {tool_ok}/{n} ({tool_ok / n:.0%})")
    print(f"Answer accuracy:      {answer_ok}/{n} ({answer_ok / n:.0%})")


if __name__ == "__main__":
    main()
