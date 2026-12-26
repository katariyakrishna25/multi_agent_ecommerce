from backend.llm import GET_LLM
from tools.product_api import(
    search_product,
    search_by_product_name
)
from tools.order_api import(
    search_order,
    search_order_by_number
)
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph,MessagesState,START,END
from langgraph.prebuilt import ToolNode,tools_condition

# 1. Initialize LLM
llm = GET_LLM()

# 2. Register all tools
tools=[
    search_order,
    search_order_by_number,
    search_by_product_name,
    search_product
]

# 3. Bind tools with LLM
llm_with_tools=llm.bind_tools(tools)

# 4. CREATE LLM NODE
def chatbot(state:MessagesState):

    response = llm_with_tools.invoke(
        state["messages"]
    )

    return{
        "messages":[response]
    }

# 5. CREATE LANGGRAPH WORKFLOW

builder = StateGraph(MessagesState)

#add nodes
builder.add_node("chatbot",chatbot)
builder.add_node(
    "tools",
    ToolNode(tools)
)

# add edges 
builder.add_edge(START,"chatbot")
builder.add_conditional_edges(
    "chatbot",
    tools_condition,
    {
        "tools":"tools",
        "__end__":END
    }
)
builder.add_edge("tools", "chatbot")

# 6. COMPILE GRAPH
graph = builder.compile()

# 7. USER QUERY
question = input("Ask your question : ")

result = graph.invoke({
    "messages":[
        HumanMessage(content=question)
    ]
})

# 8. DISPLAY FINAL RESPONSE

print("\n========== CONVERSATION ==========")

for message in result["messages"]:

    print("\nType", message.type)

    if message.type == "ai" and message.tool_calls:
        print("tool calls:",message.tool_calls)

    else:
        print("content:",message.content)

print("\n========== FINAL ANSWER ==========")

print(result["messages"][-1].content)