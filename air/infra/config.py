from functools import lru_cache
from dotenv import load_dotenv
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict 

PROJECT_ROOT =Path(__file__).resolve().parents[1]

class Settings(BaseSettings):
    model_config= SettingsConfigDict(
        env_file = PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
        
    )
    
    groq_api_key:str =" "
    groq_model:str = "openai/gpt-oss-120b"
    groq_temperature:float = 0.0
    groq_max_retries:int =3
    
    langsmith_tracing:bool =True
    langsmith_endpoint:str = "https://api.smith.langchain.com"
    langsmith_api_key:str = " "
    langsmith_project :str = "fincouncil-milestone2"
    
    max_agent_steps:int = 12
    app_env:str ="local"
    policies_path: Path = PROJECT_ROOT /"data"/ "policies.json"
    sample_cases_path: Path = PROJECT_ROOT / "data" /"sample_cases.json"
    
@lru_cache
def get_settings() ->Settings:
    """return a cashed settings instance"""
    return Settings()
    
        