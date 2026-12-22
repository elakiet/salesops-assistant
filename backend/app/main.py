import json
import os
import time
from collections import defaultdict, deque
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .agent import Agent
from .config import TICKETS_PATH
from .rag import DocIndex, make_embedder
from .tools import ToolRunner, tool_specs

app = FastAPI(title="Sales Ops Assistant", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class AskResponse(BaseModel):
    answer: str
    intents: list[str]
    trace: list[dict]
    latency_ms: int


@lru_cache
def get_agent() -> Agent:
    import anthropic
    runner = ToolRunner(DocIndex(make_embedder()))
    return Agent(anthropic.Anthropic(), tool_specs(), runner)


# simple limits so a public demo can't burn through the API budget
HOURLY_LIMIT = int(os.getenv("HOURLY_LIMIT", "20"))
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "200"))
_hits = defaultdict(deque)
_daily = {"day": None, "count": 0}


def rate_limit(request: Request):
    now = time.time()
    day = time.strftime("%Y-%m-%d")
    if _daily["day"] != day:
        _daily.update(day=day, count=0)
    if _daily["count"] >= DAILY_LIMIT:
        raise HTTPException(status_code=429, detail="The demo has reached its daily limit. Please try again tomorrow.")
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
    hits = _hits[ip]
    while hits and now - hits[0] > 3600:
        hits.popleft()
    if len(hits) >= HOURLY_LIMIT:
        raise HTTPException(status_code=429, detail="Too many questions in the last hour. Please try again later.")
    hits.append(now)
    _daily["count"] += 1


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, agent: Agent = Depends(get_agent), _: None = Depends(rate_limit)):
    try:
        return agent.ask(req.question)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM request failed: {e}")


@app.get("/tickets")
def tickets():
    if not TICKETS_PATH.exists():
        return []
    return [json.loads(line) for line in TICKETS_PATH.read_text().splitlines() if line.strip()]