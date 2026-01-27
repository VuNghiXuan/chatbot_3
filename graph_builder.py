from langgraph.graph import StateGraph, START, END
from state import AgentState
from nodes import NodeLogic

def create_graph(provider):
    workflow = StateGraph(AgentState)
    tools_dict = NodeLogic.get_all_tools()

    # 1. Thêm Nodes
    workflow.add_node("router", lambda s: NodeLogic.router_node(s, provider))
    workflow.add_node("summarizer", lambda s: NodeLogic.summarizer_node(s, provider))
    
    for name, func in tools_dict.items():
        workflow.add_node(name, func)

    # ---------------------------------------------------------
    # 2. THIẾT LẬP ĐIỂM BẮT ĐẦU (ENTRYPOINT) - FIX LỖI Ở ĐÂY
    # ---------------------------------------------------------
    workflow.add_edge(START, "router") 
    
    # 3. Logic điều hướng từ Router
    def router_logic(state):
        next_step = state.get("next_steps")
        if next_step == "end" or not next_step:
            return "summarizer"
        return next_step

    # Map các tool vào luồng điều hướng
    conditional_map = {name: name for name in tools_dict.keys()}
    conditional_map["summarizer"] = "summarizer"
    
    workflow.add_conditional_edges("router", router_logic, conditional_map)

    # 4. Nối các tool về summarizer và kết thúc
    for name in tools_dict.keys():
        workflow.add_edge(name, "summarizer")

    workflow.add_edge("summarizer", END)
    
    return workflow.compile()