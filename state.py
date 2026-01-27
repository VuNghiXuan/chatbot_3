# 2. File state.py (Cấu trúc dữ liệu)

from typing import Annotated, TypedDict, List
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    next_steps: List[str] 
    analysis: str