import json
import time

from .config import MAX_TOOL_ROUNDS, MODEL
from .tools import INTENTS

SYSTEM = """You are a sales operations assistant for an internal revenue team.
Use the tools to answer: query the sales database for numbers, search the playbooks for policies,
and create a ticket when someone needs help from another team.
Never guess numbers; always query the database. Amounts are in USD.
Keep answers short and clear. When you used data, mention the key figures."""


class Agent:
    def __init__(self, client, tools, runner, model=MODEL):
        self.client = client
        self.tools = tools
        self.runner = runner
        self.model = model

    def ask(self, question: str) -> dict:
        start = time.perf_counter()
        messages = [{"role": "user", "content": question}]
        trace = []
        for _ in range(MAX_TOOL_ROUNDS):
            resp = self.client.messages.create(
                model=self.model, max_tokens=1024, system=SYSTEM,
                tools=self.tools, messages=messages,
            )
            if resp.stop_reason != "tool_use":
                answer = "".join(b.text for b in resp.content if b.type == "text")
                return self._result(answer, trace, start)

            messages.append({"role": "assistant", "content": resp.content})
            results = []
            for block in resp.content:
                if block.type != "tool_use":
                    continue
                output = self.runner.run(block.name, block.input)
                trace.append({"tool": block.name, "input": block.input, "output": output})
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(output, default=str),
                    "is_error": "error" in output,
                })
            messages.append({"role": "user", "content": results})

        return self._result("I couldn't finish this request. Please try rephrasing it.", trace, start)

    def _result(self, answer, trace, start):
        intents = sorted({INTENTS.get(t["tool"], "other") for t in trace}) or ["general"]
        return {
            "answer": answer,
            "intents": intents,
            "trace": trace,
            "latency_ms": round((time.perf_counter() - start) * 1000),
        }
