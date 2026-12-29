import os
from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_groq import ChatGroq
from infra.config import Settings ,get_settings

#observability
def configure_langsmith(settings:Settings |None =None) ->bool:
    """ export langsmith env vars so langchain/langsmith traces it,
    return true when tracing is enabled with an api key.flase otherwise"""
    
    cfg = settings or get_settings()
    if not(cfg.langsmith_tracing and cfg.langsmith_api_key):
        os.environ["LANGSMITH-tracing"] = "false"
        return False
    
    os.environ["LANGSMITH_TRACING "] = "true"
    os.environ["LANGSMITH_ENDPOINT"] = cfg.langsmith_endpoint
    os.environ["LANGSMITH_API_KEY"] = cfg.langsmith_api_key
    os.environ["LANGSMITH_PROJECT"] = cfg.langsmith_project
    return True

def get_groq_llm(settings:Settings |None =None) -> BaseChatModel:
    """ create a configured Chatgroq client for tool calling and supervision"""
    cfg =settings or get_settings()
    if not(cfg.groq_api_key):
        raise ValueError(
            "GROQ_API_KEY is missing. set it in .env file"
        )
    configure_langsmith(cfg)
    return ChatGroq(
        api_key=cfg.groq_api_key,
        model = cfg.groq_model,
        temperature= cfg.groq_temperature,
        max_retries= cfg.groq_max_retries
    )