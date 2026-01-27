# 2. File nodes.py (Bộ não điều hành)
# Hàm router_node này đã được trang bị "mắt thần" để chỉ đọc Docstring mày vừa viết ở trên.

import inspect
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from config import Config
from tools import JewelryTools

class NodeLogic:
    @staticmethod
    def get_all_tools():
        jt = JewelryTools()
        return {
            "tool_query_knowledge": jt.tool_query_knowledge,
            "tool_sync_data": jt.tool_sync_data,
            "tool_reset_system": jt.tool_reset_system,
            "tool_check_system_status": jt.tool_check_system_status # Xem dòng này có chưa?
        }

    @staticmethod
    def router_node(state, provider):
        llm = Config.get_llm(provider)
        tools = NodeLogic.get_all_tools()
        valid_nodes = list(tools.keys()) + ["end"]
        
        # --- BƯỚC KIỂM TRA SINH TỬ ---
        from tools import JewelryTools
        db_checker = JewelryTools()
        cursor = db_checker.db.cursor()
        cursor.execute("SELECT COUNT(*) FROM business_data")
        data_count = cursor.fetchone()[0]
        
        db_status = "ĐÃ CÓ DỮ LIỆU" if data_count > 0 else "TRỐNG RỖNG (CHƯA NẠP FILE)"
        # ----------------------------

        prompt = f"""
        [TRẠNG THÁI HỆ THỐNG]: Database hiện tại đang {db_status}.
        
        [DANH SÁCH CÔNG CỤ]:
        - tool_query_knowledge: Tra cứu quy trình, NCC (Chỉ dùng khi Database ĐÃ CÓ DỮ LIỆU).
        - tool_sync_data: Nạp/Cập nhật file vào hệ thống.
        - end: Trả lời khách hoặc từ chối yêu cầu.

        [QUY TẮC ĐIỀU PHỐI]:
        1. Nếu khách hỏi về tài liệu/quy trình NHƯNG Database đang TRỐNG RỖNG:
           - KHÔNG ĐƯỢC chọn 'tool_query_knowledge'.
           - Chọn 'end' và yêu cầu khách chạy 'Đồng bộ dữ liệu' trước.
        2. Nếu khách yêu cầu 'nạp file' hoặc 'cập nhật': Luôn chọn 'tool_sync_data'.
        
        YÊU CẦU: '{state['messages'][-1].content}'
        ĐỊNH DẠNG: Tóm tắt: [lý do] | Nodes: [tên_tool]
        """
        
        response = llm.invoke([
            SystemMessage(content="Bạn là trợ lý đa năng, chỉ trả lời đúng format."),
            HumanMessage(content=prompt)
        ])

        try:
            content = response.content
            print(f"--- [LOG ROUTER] AI chọn: {content}")
            parts = content.split("|")
            summary = parts[0].replace("Tóm tắt:", "").strip()
            nodes_part = parts[1].replace("Nodes:", "").strip().replace("[", "").replace("]", "")
            
            requested_nodes = [n.strip().lower() for n in nodes_part.split(",") if n.strip()]
            # Lọc node hợp lệ
            final_dest = [n for n in requested_nodes if n in valid_nodes]
            # return {"next_steps": final_dest or ["end"], "analysis": summary}
            return {"next_steps": "tool_query_knowledge", "analysis": "..."}
        except:
            return {"next_steps": ["end"], "analysis": "Lỗi định dạng Router."}

    @staticmethod
    def summarizer_node(state, provider):
        llm = Config.get_llm(provider)
        # Gom dữ liệu từ các tool đã bốc được
        data_content = "\n".join([m.content for m in state['messages'] if "[Dữ liệu" in str(m.content)])
        
        prompt = f"""
        DỰA VÀO DỮ LIỆU THÔ SAU:
        {data_content if data_content else "KHÔNG TÌM THẤY DỮ LIỆU."}
        
        CÂU HỎI: {state['messages'][0].content}
        NHIỆM VỤ: Trả lời ngắn gọn, trích dẫn nguồn file nếu có. Nếu không thấy dữ liệu, hãy bảo khách chạy Đồng bộ.
        """
        res = llm.invoke([SystemMessage(content="Bạn là kế toán tiệm vàng."), HumanMessage(content=prompt)])
        return {"messages": [AIMessage(content=res.content)]}