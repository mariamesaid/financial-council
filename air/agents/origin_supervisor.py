import uuid
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage ,HumanMessage
from langgraph_supervisor import create_supervisor
from pydantic import BaseModel,Field
from agents.workers import create_worker
from core.rules import evaluate_signoff_requirements, get_doa_tier
from core.models import AgentStepTrace ,CouncilResult, ProposalInput, DecisionMemo
from infra.config import get_settings
from infra.llm import get_groq_llm

SUPERVISOR_PROMPT:str = """ you are the Chair(supervisor) of the investment committee. 
for each proposal:
1-Delegate to the compliance auditor to check DoA and regulatory rules.
2-Delegate to the quant analyst to calculate NPV,ROI, payback months and DoA tiers.
3-Delegate to the market researcher to check for external vendor/market context.
4-once all three specialists have reported back, write a concise committee summary covering:
  -Recommendation for approval or rejection.
  -Risk level assessment (Low, Medium, High).
   -key compliance , finnancial, and market findings
   -required next actions
Do not repeat worker calls once you have their reports """

class _MemoDraft(BaseModel):
    """ schema used to convert committee to a typed decision memo"""
    decision:str= Field(
        default="ESCALATE",
        description="one of : APPROVE,APPROVE_WITH_CONDITIONS,REJECT,ESCALATE"
     )
    risk_level: str =Field(default="MEDIUM",description="one of LOW, MEDIUM,HIGH")
    executive_summary:str
    compliance_findings: list[str]= Field(default_factory=list)
    financial_findings: list[str]= Field(default_factory=list)
    market_findings:list[str]= Field(default_factory=list)
    recommended_actions:list[str]= Field(default_factory=list)
    

def build_council_graph(llm:BaseChatModel):
    """build and compile langgrapgh supervisor workflow.
    Accepting 'llm' as an argument(dependency Injection) lets test swap in a fake llm"""
    workers= create_worker(llm)
    workflow = create_supervisor(
        agents = workers,
        model =llm,
        prompt =SUPERVISOR_PROMPT,
        supervisor_name ="council_chair",
        output_mode="full_history"
    )
    return workflow.compile()

def format_proposal_prompt(proposal:ProposalInput) ->str:
    """format proposalinput into a clear prompt for the supervisor"""
    return(
        f"Review this proposal:\n" #removed commas
        f"Title:{proposal.title}\n"
        f"Department :{proposal.department}\n"
        f"Vendor: {proposal.vendor}\n"
        f"Cost (usd):${proposal.amount:,.2f}\n"
        f"Expected Annual benefit(usd): ${proposal.expected_annual_benefit:,.2f}\n"
        f"project_horizon:{proposal.project_years} years\n"
        f"Details:{proposal.description}"
    )
    
def extract_trace(messages: list[BaseMessage]) ->list[AgentStepTrace]:
    """covert langgraph messages into a clean readable trace"""
    trace =list[AgentStepTrace] =[]
    for msg in messages:
        speaker= getattr(msg,'name',None) or msg.type
        content=str(msg.content).strip()
        tool_calls= getattr(msg,"tool_calls",None) or []
        
        if tool_calls:
            call_desc = ",".join(f"{tc['name']}({tc.get('args',{} )})" for tc in tool_calls)
            trace.append(AgentStepTrace(speaker=speaker ,step_type="tool" ,content =call_desc))#replaced tool_calls with "tool"
        elif content:
            trace.append(AgentStepTrace(speaker=speaker,step_type= step_type,content=content))#replaced msg.type with step_type
            
    return trace

def synthesize_memo(
    llm=BaseChatModel,
    proposal=ProposalInput,
    messages = list[BaseMessage],
) ->DecisionMemo:
    """ extract a structured decision memo and apply deterministic core rules"""
    doa_tier =get_doa_tier(proposal.amount)
    final_text = str([messages][-1]).content.strip() if messages else " No committee output"
    
    try:
        structured_llm=llm.with_structured_output(_MemoDraft)
        draft = structured_llm.invoke(
            [
                HumanMessage(
                    content=(
                        "convert this Fincouncil comiittee review into the required structured memo"
                        f"proposal:{proposal.title} (${proposal.amount:,.2f})\n\n"
                        f"committee output:\n{final_text}"
                    )
                )
            ]
        )       
        decision =(
            draft.decision
            if draft.decision in{"APPROVE","APPROVE_WITH_CONDITIONS","REJECT","ESCALATE"}
            else "ESCALATE"
        )
        
        risk_level= draft.risk_level if draft.risk_level in{"LOW","MEDIUM","HIGH"} else "MEDIUM" 
        summary = draft.executive_summary
        compliance_findings= draft.compliance_findings
        financial_findings = draft.financial_findings
        market_findings= draft.market_findings
        recommended_actions =draft.recommended_actions
    except Exception:
        decision="APPROVE WITH_CONDITIONS"
        risk_level="MEDIUM"
        summary= final_text
        compliance_findings=[]
        financial_findings=[]
        market_findings=[]
        recommended_actions =["review detailed agent trace before final sign off."]
        
        need_signoff , signoff_reason = evaluate_signoff_requirements(
        amount = proposal.amount,
        decision =decision,
        risk_level =risk_level,
        )
        
    return  DecisionMemo(
        decision=decision,
        risk_level=risk_level,
        doa_tier=doa_tier,
        needs_human_review =need_signoff,
        signoff_reason =signoff_reason,
        executive_summary=summary,
        compliance_findings=compliance_findings,
        financial_findings=financial_findings,
        market_findings=market_findings,
        recommended_action=recommended_actions,
        )
def run_council(
    proposal: ProposalInput,
    llm: BaseChatModel | None = None,
    recursion_limit: int = 30,
) -> CouncilResult:
    """Run one proposal through the council and return the memo and agent trace."""
    llm = llm or get_groq_llm()
    run_id = str(uuid.uuid4())
    graph = build_council_graph(llm)

    state = graph.invoke(
        {"messages": [HumanMessage(content=format_proposal_prompt(proposal))]},
        config={"recursion_limit": recursion_limit, "run_name": f"council-{run_id}"},
    )
    messages = state["messages"]

    return CouncilResult(
        run_id=run_id,
        proposal=proposal,
        memo=synthesize_memo(llm, proposal, messages),
        trace=extract_trace(messages),
    )
        