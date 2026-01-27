# 4. File tools.py (Các ngăn kéo dữ liệu)

from langchain_core.messages import AIMessage

class JewelryTools:

    def tool_debt(self, state):
        """Truy xuất thông tin công nợ, tiền nợ của khách hàng hoặc nhà cung cấp."""
        return {"messages": [AIMessage(content="🏦 [Dữ liệu]: Công nợ hiện là 50 triệu VNĐ.")]}

    def tool_price(self, state):
        """Lấy giá vàng niêm yết mới nhất (vàng 999, 18k, 24k)."""
        return {"messages": [AIMessage(content="💰 [Dữ liệu]: Giá vàng hôm nay 8.1 triệu VNĐ/chỉ.")]}

    def tool_inventory(self, state):
        """Kiểm tra số lượng hàng hóa, nhẫn, trang sức còn tồn trong kho."""
        return {"messages": [AIMessage(content="📦 [Dữ liệu]: Tồn kho Nhẫn trơn còn 10 chỉ.")]}

    def tool_staff(self, state):
        """Xem danh sách nhân sự trực ca hoặc quản lý tiệm hôm nay."""
        return {"messages": [AIMessage(content="👨‍💼 [Dữ liệu]: Quản lý: Nguyễn Văn A.")]}
        return {"messages": [AIMessage(content="👨‍💼 [Dữ liệu]: Quản lý: Nguyễn Văn A.")]}