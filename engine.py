import os
import pandas as pd
from docx import Document

class DataEngine:
    def read_file(self, file_path):
        ext = os.path.splitext(file_path)[1].lower()
        chunks = []
        
        # 1. Xử lý file Word
        if ext == '.docx':
            doc = Document(file_path)
            full_text = [para.text for para in doc.paragraphs if para.text.strip()]
            content = "\n".join(full_text)
            chunks.append({"content": content, "metadata": {"type": "word"}})
            
        # 2. Xử lý file Excel (Quy trình dạng bảng hoặc danh mục NCC)
        elif ext == '.xlsx':
            df = pd.read_excel(file_path)
            # Chuyển mỗi dòng thành một đoạn văn bản để AI dễ đọc
            for _, row in df.iterrows():
                row_text = " | ".join([f"{col}: {val}" for col, val in row.items()])
                chunks.append({"content": row_text, "metadata": {"type": "excel"}})
        
        # 3. Xử lý file Text
        elif ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                chunks.append({"content": f.read(), "metadata": {"type": "text"}})
                
        return chunks