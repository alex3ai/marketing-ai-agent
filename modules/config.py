import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # APIs
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    SERPER_API_KEY = os.getenv("SERPER_API_KEY")
    
    # Google Sheets
    SHEETS_NAME = os.getenv("GOOGLE_SHEETS_NAME", "Marketing_AI_CRM")
    CREDENTIALS_PATH = os.getenv(
        "GOOGLE_CREDENTIALS_PATH", 
        "/opt/airflow/config/google_credentials.json"
    )
    
    # Agente
    MIN_SCORE = int(os.getenv("MIN_LEAD_SCORE", 40))
    MAX_CONCURRENT = int(os.getenv("MAX_CONCURRENT_LEADS", 5))
    
    # Modelo (Gemini Flash = Otimizado para custo)
    MODEL_NAME = "gemini-1.5-flash-latest"
    TEMPERATURE = 0.7

config = Config()