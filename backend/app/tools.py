import json
import uuid
from datetime import datetime, timezone

from .config import TICKETS_PATH
from .db import UnsafeQuery, run_query, schema

TEAMS = ["Finance Operations", "Revenue Operations", "Deal Desk", "Technical Support"]

TOOL_SPECS = [
    {
        "name": "query_sales_db",
        "description": (
            "Run a read-only SQLite SELECT query on the sales database to answer questions about "
            "deals, revenue, reps, regions, accounts or pipeline. Schema:\n" + "{schema}"
        ),
        "input_schema": {
            "type": "object",
            "properties": {"sql": {"type": "string", "description": "A single SELECT statement."}},
            "required": ["sql"],
        },
    },
    {
        "name": "search_playbooks",
        "description": "Search internal sales playbooks and policies (discounts, deal stages, renewals, request routing, product FAQ).",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "create_ticket",
        "description": "Route an internal request to the right team when the user needs help, reports a problem or asks for an action.",
        "input_schema": {
            "type": "object",
            "properties": {
                "team": {"type": "string", "enum": TEAMS},
                "summary": {"type": "string"},
                "priority": {"type": "string", "enum": ["Normal", "High"]},
            },
            "required": ["team", "summary", "priority"],
        },
    },
]

INTENTS = {"query_sales_db": "data", "search_playbooks": "knowledge", "create_ticket": "request"}


def tool_specs(db_path=None):
    s = schema(db_path) if db_path else schema()
    specs = json.loads(json.dumps(TOOL_SPECS))
    specs[0]["description"] = specs[0]["description"].replace("{schema}", s)
    return specs


class ToolRunner:
    def __init__(self, doc_index, db_path=None, tickets_path=TICKETS_PATH):
        self.doc_index = doc_index
        self.db_path = db_path
        self.tickets_path = tickets_path

    def run(self, name: str, args: dict) -> dict:
        try:
            if name == "query_sales_db":
                return run_query(args["sql"], self.db_path) if self.db_path else run_query(args["sql"])
            if name == "search_playbooks":
                return {"results": self.doc_index.search(args["query"])}
            if name == "create_ticket":
                return self._create_ticket(args)
            return {"error": f"Unknown tool {name}"}
        except UnsafeQuery as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}

    def _create_ticket(self, args):
        if args.get("team") not in TEAMS:
            return {"error": f"team must be one of {TEAMS}"}
        ticket = {
            "id": "T-" + uuid.uuid4().hex[:6].upper(),
            "team": args["team"],
            "summary": args["summary"],
            "priority": args.get("priority", "Normal"),
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        with open(self.tickets_path, "a") as f:
            f.write(json.dumps(ticket) + "\n")
        return ticket
