# 3. File config.py (Quản lý các "Giáo sư")
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

load_dotenv(override=True)

class Config:
    @staticmethod
    def get_llm(provider):
        if provider == "Ollama":
            return ChatOllama(
                model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"), 
                base_url=os.getenv("OLLAMA_BASE_URL")
            )
        elif provider == "Groq":
            return ChatGroq(model="mixtral-8x7b-32768")
        else:
            return ChatGoogleGenerativeAI(model="gemini-1.5-flash")