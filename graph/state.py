from typing import Literal
from langgraph.graph import MessagesState

UserRole = Literal["customer", "admin"]


class EcommerceState(MessagesState):
    next_agent: str
    role: str