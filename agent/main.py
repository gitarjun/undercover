"""The UnderCover Agent."""

import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent.tools import TOOLS

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
        rate_limiter=InMemoryRateLimiter(
            requests_per_second=0.3,
            check_every_n_seconds=0.1,
            max_bucket_size=1,
        ),
    )


def post_step(claim_id: str, kind: str, content: str) -> None:
    """Record one streamed agent step in the backend."""
    with backend() as client:
        response = client.post(
            f"/api/claims/{claim_id}/steps",
            json={"kind": kind, "content": content},
        )
    response.raise_for_status()


def record_message(claim_id: str, message: BaseMessage) -> str | None:
    """Record one model or tool message and return final model text."""
    if isinstance(message, HumanMessage):
        return None
    if isinstance(message, ToolMessage):
        content = json.dumps({"name": message.name, "content": message.content})
        post_step(claim_id, "tool_result", content)
        return None
    if isinstance(message, AIMessage):
        for call in message.tool_calls:
            post_step(
                claim_id,
                "tool_call",
                json.dumps({"name": call["name"], "args": call["args"]}),
            )
        if message.text:
            post_step(claim_id, "message", message.text)
            return message.text
    return None


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    with backend() as client:
        started = client.post(
            f"/api/claims/{claim_id}/start", json={"thread_id": thread_id}
        )
        started.raise_for_status()
        instructions = client.get("/api/instructions")
        instructions.raise_for_status()

    agent = create_agent(llm or model(), tools=TOOLS, system_prompt=instructions.text)
    stream: Any = agent.stream(
        {"messages": [{"role": "user", "content": f"Claim {claim_id}"}]},
        config={"configurable": {"thread_id": thread_id}},
        stream_mode="values",
    )
    recorded = 1
    final_reply = ""
    for state in stream:
        messages: list[BaseMessage] = state["messages"]
        for message in messages[recorded:]:
            reply = record_message(claim_id, message)
            if reply is not None:
                final_reply = reply
        recorded = len(messages)
    return final_reply
