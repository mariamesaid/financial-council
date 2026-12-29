from langchain.agents import create_agent
#from langchain_core.agents import AgentExecutor
from langchain_core.language_models.chat_models import BaseChatModel
from agents.tools import check_policy, calculate_financials, search_web


def create_worker(llm: BaseChatModel, agent_name: str = "WorkerAgent") -> list: #replaced AgentExecutor with List
    """Create a worker agent with specific tools."""
    compliance_auditor =create_agent(
        model=llm,
        tools=[check_policy],
        name= "compliance_auditor",
        system_prompt=(
        "You are a compliance auditor."
        "your task is to ensure that all financial operations and decisions comply with internal policies and regulations."
        "you will use tools to check policies and calculate financial metrics to ensure compliance."
        "Only call the tools you were given. Never call browser, open_file, python or any other tool that is not in your tool list.If you do not need a tool, answer in plain text."
        ),
    )
    
    quant_analyst = create_agent(
        model=llm,
        tools=[calculate_financials],
        name="quantitave_analyst",
        system_prompt=(
        "You are a quantitative analyst."
        "your task is to analyze financial data and provide insights on investment opportunities."
        "you will use tools to calculate financial metrics and assess the viability of projects."
        "Only call the tools you were given. Never call browser, open_file, python or any other tool that is not in your tool list. If you do not need a tool, answer in plain text."
        ),
    )
    
    market_research= create_agent(
        model=llm,
        tools=[search_web],
        name="market_researcher",
        system_prompt=(
        "You are a market researcher."
        "your task is to gather information on market trends, competitors, and potential investment opportunities."
        "you will use tools to perform web searches and provide relevant information to support decision-making."
        "Only call the tools you were given. Never call browser, open_file, python or any other tool that is not in your tool list.If you do not need a tool, answer in plain text."
        ),
    )
    return [compliance_auditor, quant_analyst, market_research]
    