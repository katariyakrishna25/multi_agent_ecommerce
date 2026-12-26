
from backend.llm import GET_LLM

from tools.order_api import (
    search_order,
    search_order_by_number
)

from langchain_core.messages import SystemMessage


# 1. Register Order Tools
order_tools = [
    search_order,
    search_order_by_number
]


# 2. Initialize Order LLM
order_llm = GET_LLM().bind_tools(order_tools)


# 3. Order Agent Node
def order_agent(state):

    system_prompt = SystemMessage(
        content="""
        You are an Order Specialist Agent
        for an E-Commerce application.

        Your responsibilities:
        1. Search orders by order ID.
        2. Search orders by order number.
        3. Provide customer and product details.
        4. Explain payment status.
        5. Explain order status.

        IMPORTANT RULES:

        - For an order number like ORD20260001,
          ALWAYS call search_order_by_number.
        - For an order ID, call search_order.
        - Always use tools to retrieve actual order data.
        - Never invent order information.
        - Never say an order is missing without
          checking the appropriate tool.
        - If the order number is missing, ask the user.
        - After receiving tool results, provide
          the actual order details.

        Display:
        - Order Number
        - Customer Name
        - Product Name
        - Quantity
        - Total Amount
        - Payment Status
        - Order Status
        - Order Date
        - Delivery Date

        Never give a generic specialist connection message.
        """
    )

    response = order_llm.invoke(
        [system_prompt] + state["messages"]
    )

    # Debug output
    print("\n===== ORDER AGENT =====")
    print("Tool Calls:", response.tool_calls)
    print("Response:", response.content)

    return {
        "messages": [response]
    }
