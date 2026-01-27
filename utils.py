import streamlit as st

from nodes import NodeLogic

class GraphUtils:
    @staticmethod
    def generate_mermaid(current_node, highlights):
        # Code Mermaid cơ bản của mày (START -> router -> ...)
        # Chú ý: Các tên Node ở đây phải khớp 100% với tên trong Mapping (BangGia, SanPham...)
        mermaid_code = """
        graph TD
            START((Bắt đầu)) --> router{Điều phối}
            router -- Phân loại --> BangGia[Bảng Giá]
            router -- Phân loại --> SanPham[Sản Phẩm]
            router -- Phân loại --> GiaoDich[Giao Dịch]
            router -- Phân loại --> QT_PMV[Quy Trình]
            router -- Phân loại --> KhachHang[Khách Hàng]
            
            BangGia --> summarizer
            SanPham --> summarizer
            GiaoDich --> summarizer
            QT_PMV --> summarizer
            KhachHang --> summarizer
            
            summarizer --> END((Kết thúc))
        """
        
        # Tô màu đỏ cho Node đang chạy hiện tại
        if current_node:
            mermaid_code += f"\n    style {current_node} fill:#FF4B4B,stroke:#333,stroke-width:4px,color:#fff"
        
        # Tô màu vàng cho các Node đã đi qua
        for h in highlights:
            if h != current_node:
                mermaid_code += f"\n    style {h} fill:#FFA500,stroke:#333,color:#fff"
                
        return mermaid_code