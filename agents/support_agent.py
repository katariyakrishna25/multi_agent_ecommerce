from langchain_core.messages import SystemMessage
from backend.llm import GET_LLM
from tools.support_tools import draft_support_ticket, get_support_policy

support_tools = [get_support_policy, draft_support_ticket]
support_llm = GET_LLM().bind_tools(support_tools)

SUPPORT_SYSTEM_PROMPT = """
You are the Customer Support & Policy Agent for an E-Commerce store.

Responsibilities:
- Answer return window, refund timeline, shipping SLA, and damaged/missing item questions using `get_support_policy`.
- When a customer reports an order problem (wrong size, damaged item, missing piece, delayed refund), use `draft_support_ticket` to summarize the escalation clearly.
- Do NOT invent order tracking numbers, payment statuses, or revenue figures. If live order lookup is needed, tell the customer to share their Order ID for order tracking.

Rules:
- Keep answers concise, empathetic, and policy-accurate.
- Use bullet points for multi-step return/refund instructions.
""".strip()


def support_agent(state):
    response = support_llm.invoke(
        [SystemMessage(content=SUPPORT_SYSTEM_PROMPT)] + state["messages"]
    )
    return {"messages": [response]}