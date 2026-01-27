import streamlit as st
from streamlit_mermaid import st_mermaid
from langchain_core.messages import HumanMessage
from graph_builder import create_graph
from utils import GraphUtils
import time
import os
import sqlite3
# from tools import JewelryTools



# --- KẾT NỐI DB ĐỂ HIỂN THỊ METRIC ---
def get_db_count():
    # Sử dụng context manager (with) để đảm bảo kết nối được đóng ngay sau khi đếm
    try:
        with sqlite3.connect("jewelry_master.db", timeout=10) as conn:
            cursor = conn.cursor()
            # Thêm dòng này để vô hiệu hóa cache của SQLite
            cursor.execute("PRAGMA synchronous = OFF") 
            cursor.execute("SELECT COUNT(*) FROM business_data")
            result = cursor.fetchone()
            return result[0] if result else 0
    except Exception as e:
        print(f"Lỗi đếm DB: {e}")
        return 0

# --- CẤU HÌNH HỆ THỐNG ---
DATA_DIR = "./data_input"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

st.set_page_config(page_title="Vũ Nghi Xuân AI", layout="wide")

# Khởi tạo Session State
if "messages" not in st.session_state: st.session_state.messages = []
if "last_node" not in st.session_state: st.session_state.last_node = "S"
if "path_highlights" not in st.session_state: st.session_state.path_highlights = []
if "logs" not in st.session_state: st.session_state.logs = []

# --- SIDEBAR: CẤU HÌNH & NẠP FILE ---
with st.sidebar:
    st.title("⚙️ Hệ Thống")
    
    # Hiển thị Metric số lượng dữ liệu
    st.sidebar.metric("Dữ liệu trong não", f"{get_db_count()} đoạn")
    
    provider = st.selectbox("Bộ não AI", ["Ollama", "Gemini", "Groq"])
    show_flow = st.toggle("🔍 Xem luồng thực thi", value=True)
    
    st.divider()
    st.subheader("📁 Nạp Dữ liệu Nghiệp vụ")
    uploaded_files = st.file_uploader(
        "Tải lên file (Excel, Doc, CSV, Txt...)", 
        accept_multiple_files=True,
        type=['xlsx', 'xls', 'csv', 'docx', 'txt']
    )
    
    col_sync, col_reset = st.columns(2)
    
    with col_sync:
        if st.button("🚀 Đồng bộ"):
            if uploaded_files:
                for uploaded_file in uploaded_files:
                    file_path = os.path.join(DATA_DIR, uploaded_file.name)
                    with open(file_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                
                graph = create_graph(provider)
                for event in graph.stream({"messages": [HumanMessage(content="Cập nhật dữ liệu hệ thống")]}):
                    pass 
                
                st.success("Hệ thống đã học xong!")
                st.rerun()
            else:
                st.warning("Hãy chọn file trước!")

    # --- NÚT XÓA DATABASE MÀY CẦN Ở ĐÂY ---
    with st.expander("⚠️ Quản lý dữ liệu hệ thống"):
        st.warning("Hành động này sẽ xóa sạch 'não bộ' AI.")
        if st.button("🧹 Xóa sạch Database", use_container_width=True, type="primary"):
            from tools import JewelryTools
            jt = JewelryTools()
            
            # 1. Xóa thực sự trong file .db
            jt.tool_reset_system(state={}) 
            
            # 2. Xóa sạch lịch sử chat hiện tại để tránh xung đột
            st.session_state.messages = []
            st.session_state.logs = []
            
            st.success("Đã quét sạch não bộ!")
            
            # 3. Ép Streamlit chạy lại từ đầu để hàm get_db_count() cập nhật số 0
            st.rerun()

        if st.button("🔄 Reset Chat (Chỉ xóa lịch sử)", use_container_width=True):
            st.session_state.messages = []
            st.session_state.logs = []
            st.session_state.path_highlights = []
            st.session_state.last_node = "S"
            st.rerun()



# --- GIAO DIỆN CHÍNH ---
col_chat, col_flow = st.columns([1.2, 0.8])

with col_chat:
    st.title("💎 Jewelry Smart Agent")
    for m in st.session_state.messages:
        with st.chat_message("user" if isinstance(m, HumanMessage) else "assistant"):
            st.markdown(m.content)

    if prompt := st.chat_input("Hỏi về nghiệp vụ tiệm vàng..."):
        st.session_state.messages.append(HumanMessage(content=prompt))
        st.session_state.path_highlights = []
        st.session_state.logs = []
        
        graph = create_graph(provider)
        
        with st.chat_message("user"):
            st.markdown(prompt)

        # Tạo một placeholder trống ở cột bên phải để ghi đè sơ đồ Mermaid
        with col_flow:
            mermaid_placeholder = st.empty()

        with st.status("🤖 AI đang suy luận...") as status:
            for event in graph.stream({"messages": [HumanMessage(content=prompt)]}):
                for node_name, output in event.items():
                    # 1. Cập nhật trạng thái Node
                    st.session_state.last_node = node_name
                    if node_name not in ["summarizer", "router"]:
                        st.session_state.path_highlights.append(node_name)
                    
                    if node_name == "router":
                        st.session_state.logs.append(f"🧠 {output.get('analysis', 'Đang phân tích nghiệp vụ...')}")

                    # 2. CẬP NHẬT SƠ ĐỒ NGAY LẬP TỨC
                    with mermaid_placeholder:
                        st.subheader("📍 Luồng thực thi")
                        # Thêm key ngẫu nhiên để force Streamlit render lại component
                        st_mermaid(
                            GraphUtils.generate_mermaid(node_name, st.session_state.path_highlights), 
                            height=500, key=f"flow_{time.time()}"
                        )

                    # 3. Hiển thị tin nhắn AI (nếu có)
                    if "messages" in output:
                        new_msg = output["messages"][-1]
                        st.session_state.messages.append(new_msg)
                        with col_chat:
                            with st.chat_message("assistant"):
                                st.markdown(new_msg.content)
                    
                    # Cho AI nghỉ 0.5s để người dùng kịp thấy node nó tô đỏ
                    time.sleep(0.5) 
            
            status.update(label="✅ Xong!", state="complete")
        
        # Cuối cùng mới rerun để đồng bộ toàn bộ session state
        # st.rerun()

# --- CỘT PHẢI: SƠ ĐỒ ---
if show_flow and col_flow:
    with col_flow:
        st.subheader("📍 Luồng thực thi")
        st_mermaid(
            GraphUtils.generate_mermaid(st.session_state.last_node, st.session_state.path_highlights), 
            height=500, key="static_m"
        )
        if st.session_state.logs:
            st.subheader("🛠 Bảng đối soát")
            for log in st.session_state.logs:
                st.info(log)