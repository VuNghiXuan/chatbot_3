import sqlite3
import redis
import json
import time
import os
from datetime import datetime
from engine import DataEngine
from langchain_core.messages import AIMessage

class JewelryTools:
    _redis_status_notified = False 

    def __init__(self):
        self.engine = DataEngine()
        self.data_dir = "./data_input"
        
        # 1. Kết nối Redis
        self.redis_active = False
        self.redis = None
        try:
            self.redis = redis.StrictRedis(
                host="localhost", port=6379, db=0, 
                decode_responses=True, socket_connect_timeout=0.5
            )
            self.redis.ping()
            self.redis_active = True
            if not JewelryTools._redis_status_notified:
                print("✅ [HỆ THỐNG]: Redis Online.")
                JewelryTools._redis_status_notified = True
        except:
            if not JewelryTools._redis_status_notified:
                print("⚠️ [HỆ THỐNG]: Redis Offline. Dùng SQLite dự phòng.")
                JewelryTools._redis_status_notified = True

        # 2. Kết nối SQLite
        self.db = sqlite3.connect("jewelry_master.db", check_same_thread=False)
        self._init_db()

    def _init_db(self):
        cursor = self.db.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS business_data 
                          (id INTEGER PRIMARY KEY, source TEXT, chunk_content TEXT, metadata TEXT)''')
        self.db.commit()

    def tool_reset_system(self, state):
        try:
            cursor = self.db.cursor()
            # 1. Xóa dữ liệu
            cursor.execute("DELETE FROM business_data")
            # 2. Reset ID tự tăng
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='business_data'")
            # 3. QUAN TRỌNG NHẤT: Lưu thay đổi xuống ổ cứng
            self.db.commit() 
            # 4. Thu gọn file
            cursor.execute("VACUUM")
            self.db.commit() 
            
            print("--- [HỆ THỐNG]: Đã commit xóa sạch DB.")
            return {"messages": [AIMessage(content="Đã dọn sạch!")], "analysis": "Reset thành công"}
        except Exception as e:
            return {"messages": [AIMessage(content=f"Lỗi: {str(e)}")]}

    def tool_query_knowledge(self, state, source_filter=None):
        """Hàm truy vấn đa năng, lọc theo nghiệp vụ được chỉ định."""
        user_query = state['messages'][-1].content.lower()
        cursor = self.db.cursor()

        # Lấy từ khóa tìm kiếm (bỏ qua các từ vô nghĩa)
        search_term = user_query.split()[-1] if len(user_query.split()) > 0 else user_query

        # Thực hiện SQL lọc theo Nguồn (Source)
        sql = "SELECT chunk_content, source FROM business_data WHERE source LIKE ? AND chunk_content LIKE ? LIMIT 5"
        cursor.execute(sql, (f"%{source_filter}%", f"%{search_term}%"))
        rows = cursor.fetchall()

        if not rows:
            return {"messages": [AIMessage(content=f"Không thấy dữ liệu {source_filter} cho '{search_term}'.")]}

        context = "\n".join([f"📝 [{r[1]}]: {r[0]}" for r in rows])
        return {"messages": [AIMessage(content=context)]}

    def tool_sync_data(self, state):
        """Làm mới: Xóa sạch rác và nạp lại nội dung thực tế từ data_input."""
        cursor = self.db.cursor()
        
        # Lọc file, bỏ qua file tạm ~$ của Windows/Office
        files = [f for f in os.listdir(self.data_dir) 
                 if f.endswith(('.docx', '.xlsx', '.txt')) and not f.startswith('~$')]
        
        if not files:
            cursor.execute("DELETE FROM business_data")
            self.db.commit()
            return {"messages": [AIMessage(content="⚠️ Không có file hợp lệ trong 'data_input'.")]}

        # Xóa cũ trước khi nạp mới
        cursor.execute("DELETE FROM business_data")
        
        total_chunks = 0
        for f in files:
            path = os.path.join(self.data_dir, f)
            try:
                data_chunks = self.engine.read_file(path) 
                for chunk in data_chunks:
                    # Loại bỏ khoảng trắng thừa và kiểm tra xem có chữ không
                    clean_content = chunk['content'].strip()
                    if clean_content: 
                        cursor.execute(
                            "INSERT INTO business_data (source, chunk_content) VALUES (?, ?)",
                            (f, clean_content)
                        )
                        total_chunks += 1
            except Exception as e:
                print(f"Lỗi đọc file {f}: {e}")
        
        self.db.commit()
        cursor.execute("VACUUM")
        return {"messages": [AIMessage(content=f"✅ Đã làm mới! Nạp {len(files)} file ({total_chunks} đoạn thực tế).")]}

    def tool_check_system_status(self, state):
        """Báo cáo chi tiết nội dung đang có."""
        cursor = self.db.cursor()
        cursor.execute("SELECT source, COUNT(*) FROM business_data GROUP BY source")
        rows = cursor.fetchall()
        db_info = "\n".join([f"- {r[0]}: {r[1]} đoạn văn" for r in rows]) if rows else "Trống."
        return {"messages": [AIMessage(content=f"📊 **TRẠNG THÁI NÃO**:\n{db_info}")]}