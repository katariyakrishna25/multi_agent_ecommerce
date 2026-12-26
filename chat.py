from langchain_core.messages import HumanMessage
from graph.workflow import graph

config = {
    "configurable": {"thread_id": "ecommerce_user_1"},
    "recursion_limit": 12,
}

print("MULTI AGENT E-COMMERCE AI (type 'exit' to stop)\n")

while True:
    question = input("Ask your question: ").strip()
    if question.lower() == "exit":
        break
    if not question:
        continue

    result = graph.invoke(
        {"messages": [HumanMessage(content=question)]},
        config=config,
    )
    print("\nAnswer:", result["messages"][-1].content)