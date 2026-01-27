import streamlit as st
from streamlit_mermaid import st_mermaid
import os
import time
from dotenv import load_dotenv
from typing import Annotated, TypedDict, List

# LangGraph & LangChain
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

# Models
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

# --- 0. KHỞI TẠO ---
load_dotenv(override=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_node" not in st.session_state:
    st.session_state.last_node = "S"
if "execution_logs" not in st.session_state:
    st.session_state.execution_logs = []
if "path_highlights" not in st.session_state:
    st.session_state.path_highlights = []

# --- 1. HÀM KHỞI TẠO LLM ---
def get_llm():
    provider = st.session_state.get("selected_provider", "Ollama")
    if provider == "Ollama":
        return ChatOllama(model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"), base_url=os.getenv("OLLAMA_BASE_URL"))
    elif provider == "Groq":
        return ChatGroq(model=os.getenv("GROQ_MODEL"), groq_api_key=os.getenv("GROQ_API_KEY"))
    else:
        return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL"), google_api_key=os.getenv("GOOGLE_API_KEY"))

# --- 2. STATE ---
class State(TypedDict):
    messages: Annotated[list, add_messages]
    next_steps: List[str] 
    analysis: str 

# --- 3. TOOLS ---
def tool_debt(state: State): 
    return {"messages": [AIMessage(content="🏦 [Dữ liệu]: Công nợ NCC Tân Thanh Danh hiện là 50 triệu VNĐ và 5 chỉ.")]}

def tool_price(state: State): 
    return {"messages": [AIMessage(content="💰 [Dữ liệu]: Giá vàng 9999 hôm nay niêm yết 8.1 triệu VNĐ/chỉ.")]}

def tool_inventory(state: State): 
    return {"messages": [AIMessage(content="📦 [Dữ liệu]: Tồn kho Nhẫn trơn 24K còn 10 chỉ.")]}

def tool_staff(state: State): 
    return {"messages": [AIMessage(content="👨‍💼 [Dữ liệu]: Nhân sự hôm nay: Quản lý Nguyễn Văn A.")]}

# --- 4. ROUTER NODE ---
def router_node(state: State):
    llm = get_llm()
    user_input = state['messages'][-1].content
    prompt = (
        f"Phân tích yêu cầu khách hàng: '{user_input}'\n\n"
        "NHIỆM VỤ: Liệt kê các node cần chạy, cách nhau bằng dấu phẩy.\n"
        "DANH SÁCH NODE: debt_tool, price_tool, inventory_tool, staff_tool.\n"
        "- Nếu cần tính tiền/giá trị: Phải chọn price_tool, inventory_tool.\n"
        "- Nếu không cần tool nào, trả về: end.\n\n"
        "ĐỊNH DẠNG: Tóm tắt: [nội dung] | Nodes: node1, node2"
    )
    response = llm.invoke([SystemMessage(content="Chỉ trả về tên node chính xác."), HumanMessage(content=prompt)])
    try:
        parts = response.content.split("|")
        summary = parts[0].replace("Tóm tắt:", "").strip()
        nodes_part = parts[1].replace("Nodes:", "").strip().replace("[", "").replace("]", "")
        dest = [n.strip().lower() for n in nodes_part.split(",") if n.strip()]
        valid_nodes = ["debt_tool", "price_tool", "inventory_tool", "staff_tool", "end"]
        final_dest = [n for n in dest if n in valid_nodes]
        return {"next_steps": final_dest or ["end"], "analysis": summary}
    except:
        return {"next_steps": ["end"], "analysis": "Lỗi phân tích luồng"}

# --- 5. SUMMARIZER NODE ---
def summarizer_node(state: State):
    llm = get_llm()
    tool_data = [m.content for m in state['messages'] if isinstance(m, AIMessage) and "[Dữ liệu]" in m.content]
    context = "\n".join(tool_data)
    prompt = f"Dữ liệu: {context}\n\nTính toán tổng giá trị (Trọng lượng x Giá) và báo cáo công nợ."
    response = llm.invoke([SystemMessage(content="Bạn là trợ lý kế toán."), HumanMessage(content=prompt)])
    return {"messages": [AIMessage(content=f"📝 **BÁO CÁO CHI TIẾT:**\n{response.content}")]}

# --- 6. GRAPH BUILDER ---
builder = StateGraph(State)
builder.add_node("router", router_node)
builder.add_node("debt_tool", tool_debt)
builder.add_node("price_tool", tool_price)
builder.add_node("inventory_tool", tool_inventory)
builder.add_node("staff_tool", tool_staff)
builder.add_node("summarizer", summarizer_node)

builder.add_edge(START, "router")
builder.add_conditional_edges("router", lambda x: x["next_steps"], {
    "debt_tool": "debt_tool", "price_tool": "price_tool", 
    "inventory_tool": "inventory_tool", "staff_tool": "staff_tool", "end": END
})
for node in ["debt_tool", "price_tool", "inventory_tool", "staff_tool"]:
    builder.add_edge(node, "summarizer")
builder.add_edge("summarizer", END)
graph = builder.compile()

# --- 7. MERMAID ---
def generate_mermaid(current_id):
    active_nodes = [current_id]
    link_styles = []
    link_map = {"D": [1, 6], "P": [2, 7], "I": [3, 8], "ST": [4, 9], "SUM": [10]}
    if current_id == "E":
        highlights = st.session_state.get("path_highlights", []) + ["SUM"]
        for h in highlights:
            active_nodes.append(h)
            for idx in link_map.get(h, []):
                link_styles.append(f"linkStyle {idx} stroke:#ff4b4b,stroke-width:4px")
    class_assignments = "\n    ".join([f"class {n} active" for n in active_nodes if n])
    link_style_str = "\n    ".join(link_styles)
    return f"""
graph TD
    S([START]) --> R{{Router}}
    R -.-> D([Debt Tool])
    R -.-> P([Price Tool])
    R -.-> I([Inventory Tool])
    R -.-> ST([Staff Tool])
    R --> E([END])
    D --> SUM([Summarizer])
    P --> SUM
    I --> SUM
    ST --> SUM
    SUM --> E
    classDef default fill:#f8fafc,stroke:#e2e8f0,color:#475569
    classDef active fill:#ff4b4b,stroke:#b91c1c,color:#fff,stroke-width:3px
    classDef routerStyle fill:#f0f9ff,stroke:#0ea5e9,color:#0369a1
    class R routerStyle
    {class_assignments}
    {link_style_str}
    """.strip()

node_map = {"router": "R", "debt_tool": "D", "price_tool": "P", "inventory_tool": "I", "staff_tool": "ST", "summarizer": "SUM", "END": "E"}

# --- 8. UI GIAO DIỆN ---
st.set_page_config(page_title="Jewelry Agent Pro", layout="wide")

with st.sidebar:
    st.title("⚙️ Cài đặt")
    st.selectbox("Model", ["Ollama", "Groq", "Gemini"], key="selected_provider")
    # NÚT CHỐT: KIỂM TRA LUỒNG
    show_flow = st.toggle("🔍 Kiểm tra luồng & Sơ đồ", value=False)
    if st.button("🗑️ Reset Chat"):
        st.session_state.messages, st.session_state.last_node, st.session_state.execution_logs = [], "S", []
        st.session_state.path_highlights = []
        st.rerun()

st.title("🚀 Smart Jewelry Agent")

# Tự động thay đổi layout dựa trên nút gạt
if show_flow:
    col_chat, col_graph = st.columns([1.1, 0.9])
else:
    col_chat = st.container()
    col_graph = None

with col_chat:
    chat_container = st.container(height=550)
    with chat_container:
        for m in st.session_state.messages:
            with st.chat_message("user" if isinstance(m, HumanMessage) else "assistant"):
                st.markdown(m.content)

    if prompt := st.chat_input("Nhập câu hỏi..."):
        st.session_state.messages.append(HumanMessage(content=prompt))
        st.session_state.last_node = "S"
        st.session_state.path_highlights = []
        logs = []
        
        with st.status("🤖 Đang xử lý...", expanded=show_flow) as status:
            for event in graph.stream({"messages": [HumanMessage(content=prompt)]}):
                for node_name, output in event.items():
                    curr_id = node_map.get(node_name, "E")
                    st.session_state.last_node = curr_id
                    if curr_id in ["D", "P", "I", "ST"]: st.session_state.path_highlights.append(curr_id)
                    
                    # Cập nhật log
                    if node_name == "router":
                        logs.append(f"**🧠 LLM Phân tích:** {output.get('analysis', '')}")
                        logs.append(f"**🛤️ Kích hoạt:** `{', '.join(output.get('next_steps', []))}`")
                    else:
                        logs.append(f"**⚙️ Chạy node:** `{node_name}`")
                    
                    if "messages" in output:
                        st.session_state.messages.extend(output["messages"])
                    
                    # Chỉ vẽ lại Mermaid nếu nút Kiểm tra luồng đang BẬT
                    if show_flow and col_graph:
                        time.sleep(0.4) # Để người dùng kịp nhìn sơ đồ chạy
            
            st.session_state.last_node = "E"
            st.session_state.execution_logs = logs
            status.update(label="✅ Xử lý xong", state="complete")
        st.rerun()

# Hiển thị phần Sơ đồ bên phải nếu nút được bật
if show_flow and col_graph:
    with col_graph:
        st.subheader("📍 Luồng thực thi")
        with st.container(border=True):
            st_mermaid(generate_mermaid(st.session_state.last_node), height=400, key=f"m_{time.time()}")
        
        if st.session_state.execution_logs:
            with st.expander("📜 Nhật ký hệ thống", expanded=True):
                for log in st.session_state.execution_logs:
                    st.markdown(log)