import sqlite3
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from config import Config
from tools import JewelryTools

class NodeLogic:
    # 1. Định nghĩa Mapping Nghiệp vụ
    MAPPING = {
        "QT_PMV": ["quy trình", "phần mềm", "thao tác", "thiết lập", "cấu hình"],
        "BangGia": ["giá", "bảng giá", "tiền bù", "ngoại tệ", "vàng"],
        "SanPham": ["sản phẩm", "nhập hàng", "kho", "nhà cung cấp", "ncc"],
        "GiaoDich": ["bán", "mua", "hóa đơn", "giao dịch", "đổi bù"],
        "KhachHang": ["khách hàng", "thành viên", "marketing", "khuyến mãi"]
    }

    @staticmethod
    def get_all_tools():
        jt = JewelryTools()
        # Các tool hệ thống cố định
        tools = {
            "tool_sync_data": jt.tool_sync_data,
            "tool_reset_system": jt.tool_reset_system,
            "tool_check_system_status": jt.tool_check_system_status
        }
        
        # Tự động tạo Tool động từ Mapping
        for business_key in NodeLogic.MAPPING.keys():
            # Tạo một hàm bao đóng (closure) để khóa cái key lại cho mỗi tool
            def create_tool(key):
                return lambda state: jt.tool_query_knowledge(state, source_filter=key)
            
            tools[business_key] = create_tool(business_key)
            
        return tools

    @staticmethod
    def router_node(state, provider):
        llm = Config.get_llm(provider)
        valid_nodes = list(NodeLogic.get_all_tools().keys())
        
        # Kiểm tra DB nhanh
        db_checker = JewelryTools()
        cursor = db_checker.db.cursor()
        cursor.execute("SELECT COUNT(*) FROM business_data")
        db_status = "READY" if cursor.fetchone()[0] > 0 else "EMPTY"

        prompt = f"""
        Bạn là Router điều phối tiệm vàng.
        [TRẠNG THÁI]: Database đang {db_status}.
        [DANH SÁCH TOOL NGHIỆP VỤ]: {list(NodeLogic.MAPPING.keys())}
        [TOOL HỆ THỐNG]: tool_sync_data (Nạp file), tool_check_system_status (Kiểm tra não).

        QUY TẮC:
        - Nếu khách hỏi về giá/vàng -> Chọn 'BangGia'.
        - Nếu khách hỏi về mua/bán -> Chọn 'GiaoDich'.
        - ... (tương tự cho các key khác).
        - Một câu hỏi có thể chọn NHIỀU tool (ví dụ: 'BangGia, GiaoDich').
        - Nếu DB EMPTY mà hỏi nghiệp vụ -> Chọn 'summarizer'.
        DANH SÁCH ID NODES BẮT BUỘC (Gõ đúng từng chữ): 
        {list(NodeLogic.get_all_tools().keys())}

ĐỊNH DẠNG: Tóm tắt: [lý do] | Nodes: [ID_NODE_CHÍNH_XÁC]

        CÂU HỎI: '{state['messages'][-1].content}'
        ĐỊNH DẠNG: Tóm tắt: [lý do] | Nodes: [tool_1, tool_2]
        """
        
        res = llm.invoke([SystemMessage(content="Chỉ trả lời đúng format."), HumanMessage(content=prompt)])
        
        try:
            nodes_part = res.content.split("|")[1].replace("Nodes:", "").strip()
            requested = [n.strip() for n in nodes_part.split(",") if n.strip() in valid_nodes]
            return {"next_steps": requested if requested else ["summarizer"], "analysis": res.content.split("|")[0]}
        except:
            return {"next_steps": ["summarizer"], "analysis": "Error parsing."}

    @staticmethod
    def summarizer_node(state, provider):
        llm = Config.get_llm(provider)
        # Lấy toàn bộ kết quả bốc được từ các nghiệp vụ
        context = "\n".join([m.content for m in state['messages'] if "📝" in str(m.content)])
        
        prompt = f"Dữ liệu: {context}\n\nCâu hỏi: {state['messages'][0].content}\nTrả lời khách lịch sự:"
        res = llm.invoke([HumanMessage(content=prompt)])
        return {"messages": [AIMessage(content=res.content)]}