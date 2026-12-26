import sqlite3
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agents.analytics_agent import analytics_agent, analytics_tools
from agents.order_agent import order_agent, order_tools
from agents.product_agent import product_agent, product_tools
from agents.supervisor import general_agent, restricted_agent, supervisor
from agents.support_agent import support_agent, support_tools
from graph.state import EcommerceState

builder = StateGraph(EcommerceState)

# Agent nodes
builder.add_node("supervisor", supervisor)
builder.add_node("product_agent", product_agent)
builder.add_node("order_agent", order_agent)
builder.add_node("analytics_agent", analytics_agent)
builder.add_node("support_agent", support_agent)
builder.add_node("general_agent", general_agent)
builder.add_node("restricted_agent", restricted_agent)

# Tool nodes
builder.add_node("product_tools", ToolNode(product_tools))
builder.add_node("order_tools", ToolNode(order_tools))
builder.add_node("analytics_tools", ToolNode(analytics_tools))
builder.add_node("support_tools", ToolNode(support_tools))

# Start
builder.add_edge(START, "supervisor")


# Safe routing
def route_agent(state):
    return state.get("next_agent", "general_agent")


builder.add_conditional_edges(
    "supervisor",
    route_agent,
    {
        "product_agent": "product_agent",
        "order_agent": "order_agent",
        "analytics_agent": "analytics_agent",
        "support_agent": "support_agent",
        "restricted_agent": "restricted_agent",
        "general_agent": "general_agent",
    },
)

builder.add_edge("restricted_agent", END)

# Product loop
builder.add_conditional_edges(
    "product_agent",
    tools_condition,
    {"tools": "product_tools", "__end__": END},
)
builder.add_edge("product_tools", "product_agent")

# Order loop
builder.add_conditional_edges(
    "order_agent",
    tools_condition,
    {"tools": "order_tools", "__end__": END},
)
builder.add_edge("order_tools", "order_agent")

# Analytics loop
builder.add_conditional_edges(
    "analytics_agent",
    tools_condition,
    {"tools": "analytics_tools", "__end__": END},
)
builder.add_edge("analytics_tools", "analytics_agent")

# Support loop
builder.add_conditional_edges(
    "support_agent",
    tools_condition,
    {"tools": "support_tools", "__end__": END},
)
builder.add_edge("support_tools", "support_agent")

# General
builder.add_edge("general_agent", END)

# Persistent SQLite checkpointer (compile always at the end)
data_dir = Path(__file__).resolve().parents[1] / "data"
data_dir.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect(str(data_dir / "checkpoints.sqlite"), check_same_thread=False)
checkpointer = SqliteSaver(conn)

graph = builder.compile(checkpointer=checkpointer)