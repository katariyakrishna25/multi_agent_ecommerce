from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from backend.llm import GET_LLM

router_llm = GET_LLM()

ANALYTICS_KEYWORDS = (
    "revenue",
    "sales",
    "analytics",
    "summary",
    "metrics",
    "low stock",
    "low-stock",
    "stock <=",
    "stock summary",
    "out of stock",
    "inventory",
    "total orders",
    "metadata",
    "missing_metadata_count",
)

SUPPORT_KEYWORDS = (
    "return",
    "refund",
    "exchange",
    "shipping",
    "delivery time",
    "damaged",
    "fat gaya",
    "broken",
    "missing",
    "wrong size",
    "complaint",
    "replace",
    "policy",
)


def _normalize_role(state) -> str:
    role = str(state.get("role", "customer")).strip().lower()
    return role if role in ("customer", "admin") else "customer"


def _format_recent_history(messages, limit: int = 6) -> str:
    recent = messages[-limit:]
    lines = []
    for msg in recent:
        role = getattr(msg, "type", "message").upper()
        content = getattr(msg, "content", "")
        if content:
            lines.append(f"{role}: {content}")
    return "\n".join(lines)


def supervisor(state):
    role = _normalize_role(state)
    last_q = str(state["messages"][-1].content).lower()

    # 1. Deterministic fast-path for analytics queries
    if any(k in last_q for k in ANALYTICS_KEYWORDS):
        if role == "admin":
            return {"next_agent": "analytics_agent", "role": role}
        return {"next_agent": "restricted_agent", "role": role}

    # 2. Deterministic fast-path for customer support & policy queries
    if any(k in last_q for k in SUPPORT_KEYWORDS):
        return {"next_agent": "support_agent", "role": role}

    # 3. LLM routing with recent history
    history_text = _format_recent_history(state["messages"])

    system_prompt = SystemMessage(
        content=f"""
        You are a Supervisor Agent for an E-Commerce Multi-Agent System.
        Current user role: {role.upper()}.
        Classify ONLY the latest user turn into one label:

        ANALYTICS: total revenue, total orders, sales summary, order status counts,
        category breakdown, low stock alerts, inventory, metadata, or business metrics.
        SUPPORT: return policy, refund timeline, shipping SLA, exchange, damaged/missing
        item, wrong size, complaint, or support ticket escalation.
        PRODUCT: product search, brand, category, price, stock, discount, rating, or product catalog.
        ORDER: order search, order ID, order number, order list, payment/shipping status.
        GENERAL: greetings, capabilities, or general shopping help.

        Return ONLY ONE WORD: ANALYTICS, SUPPORT, PRODUCT, ORDER, or GENERAL.
        """
    )

    response = router_llm.invoke([system_prompt, HumanMessage(content=history_text)])
    decision = str(response.content).strip().upper()

    if "ANALYTICS" in decision:
        next_agent = "analytics_agent" if role == "admin" else "restricted_agent"
    elif "SUPPORT" in decision:
        next_agent = "support_agent"
    elif "PRODUCT" in decision:
        next_agent = "product_agent"
    elif "ORDER" in decision:
        next_agent = "order_agent"
    else:
        next_agent = "general_agent"

    return {"next_agent": next_agent, "role": role}


def restricted_agent(state):
    msg = AIMessage(
        content=(
            "Store analytics, revenue reports, and inventory audits are restricted to **Admin** accounts. "
            "Main aapki product search, price/reviews, aur order tracking mein madad kar sakta hoon."
        )
    )
    return {"messages": [msg]}


def general_agent(state):
    llm = GET_LLM()
    role = _normalize_role(state)
    system_prompt = SystemMessage(
        content=f"""
        You are a helpful E-Commerce AI Assistant.
        Current user role: {role}.
        Handle greetings and general questions clearly without inventing product, order, or revenue data.
        """
    )
    response = llm.invoke([system_prompt] + state["messages"])
    return {"messages": [response]}