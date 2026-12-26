import traceback
from fastapi import APIRouter, Header, HTTPException
from langchain_core.messages import HumanMessage, ToolMessage
from pydantic import BaseModel, Field

from backend.auth import decode_and_fetch_user
from backend.cache import QueryCache
from graph.workflow import graph

router = APIRouter(prefix="/api", tags=["AI Assistant"])
cache = QueryCache()


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    thread_id: str = "ecommerce_user_1"
    role: str = "customer"  # Ignored for auth; kept only for backward-compatible clients


class ChatResponse(BaseModel):
    answer: str
    thread_id: str
    role: str = "customer"
    agent_used: str = "general_agent"
    cache_hit: bool = False


def _sanitize_messages(messages):
    cleaned = []
    for m in messages:
        if isinstance(m, ToolMessage) and (
            m.content is None or str(m.content).strip() == ""
        ):
            cleaned.append(
                ToolMessage(
                    content='{"error": "empty tool output"}',
                    tool_call_id=m.tool_call_id,
                    name=getattr(m, "name", None),
                )
            )
        else:
            cleaned.append(m)
    return cleaned


def _normalize_role(role: str | None) -> str:
    val = (role or "customer").strip().lower()
    return val if val in ("customer", "admin") else "customer"


def _resolve_role_from_header(authorization: str | None) -> str:
    if not authorization:
        return "customer"

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    user = decode_and_fetch_user(token.strip())
    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail="Account disabled")

    return _normalize_role(user.get("role"))


@router.get("/products")
def products_check():
    return {
        "status": "success",
        "message": "e-commerce AI running successfully",
    }


@router.get("/admin/top-questions")
def top_questions(
    limit: int = 20,
    authorization: str | None = Header(default=None),
):
    role = _resolve_role_from_header(authorization)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return {"items": cache.top_questions(limit=limit)}


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    authorization: str | None = Header(default=None),
):
    try:
        role = _resolve_role_from_header(authorization)
        config = {
            "configurable": {"thread_id": request.thread_id},
            "recursion_limit": 20,
        }

        # 1. Question-aware cache check (customer non-dynamic queries only)
        cached = cache.get(request.question, role)
        if cached:
            return ChatResponse(
                answer=str(cached["answer"]),
                thread_id=request.thread_id,
                role=role,
                agent_used=str(cached.get("agent_used", "general_agent")),
                cache_hit=True,
            )

        # 2. Sanitize existing thread messages in checkpointer before invoking
        existing_messages = []
        try:
            current_state = graph.get_state(config)
            if current_state and current_state.values:
                existing_messages = _sanitize_messages(
                    current_state.values.get("messages", [])
                )
        except Exception:
            existing_messages = []

        input_payload = {
            "messages": existing_messages + [HumanMessage(content=request.question)],
            "role": role,
        }

        # 3. Execute Multi-Agent Graph
        result = graph.invoke(input_payload, config=config)

        messages = result.get("messages", [])
        if not messages:
            raise ValueError("agent did not return any messages")

        answer = str(messages[-1].content)
        agent_used = str(result.get("next_agent", "general_agent"))

        # 4. Store in cache only when eligible
        cache.set(request.question, role, answer, agent_used)

        return ChatResponse(
            answer=answer,
            thread_id=request.thread_id,
            role=role,
            agent_used=agent_used,
            cache_hit=False,
        )

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))