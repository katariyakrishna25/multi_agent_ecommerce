from backend.llm import GET_LLM

from tools.product_api import(
    search_product,
    search_by_product_name
)
from langchain_core.messages import SystemMessage

# 1. Register Product Tools

product_tools=[
    search_product,
    search_by_product_name
]

# 2. Initialize Product LLM

product_llm = GET_LLM().bind_tools(product_tools)

# 3. Product Agent Node 

def product_agent(state):

   system_prompt= SystemMessage(
        content="""
        You are a Product Specialist Agent
        for an E-Commerce application.

        Your responsibilities:
        - Search products by name.
        - Search products by brand.
        - Search products by category.
        - Find product prices.
        - Find discounts and stock.
        - Provide product ratings.

        IMPORTANT TOOL RULES:

        1. You MUST call an appropriate product tool
           before answering any product search question.

        2. For brand searches such as Samsung, Apple,
           Sony and Dell, use search_by_product_name.

        3. For category searches such as Electronics,
           Clothing and Furniture, use search_product.

        4. Never invent product information.

        5. Never provide generic messages like
           "Let me connect you with a specialist".

        6. After receiving tool results, explain
           the actual product details to the user.

        7. If no products are found, say so clearly.

        Display:
        - Product name
        - Brand
        - Category
        - Price
        - Discount
        - Stock
        - Rating

        You are responsible for completing the
        product search yourself.
        """

    )

   response = product_llm.invoke(
      [system_prompt]+state["messages"]
   )
   
   print("\n===== PRODUCT AGENT =====")
   print("tool calls:",response.tool_calls)
   print("Agent response:",response.content)

   return{
      "messages":[response]
   }