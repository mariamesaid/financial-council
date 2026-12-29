import logging
import uuid

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph_supervisor import create_supervisor
from pydantic import BaseModel, Field

from agents.workers import create_worker
from core.models import AgentStepTrace, CouncilResult, DecisionMemo, ProposalInput
from core.rules import evaluate_signoff_requirements, get_doa_tier
from infra.llm import get_groq_llm

logger = logging.getLogger(__name__)

SUPERVISOR_PROMPT: str = """You are the Chair (supervisor) of the investment committee.
For each proposal:
1. Delegate to the compliance auditor to check DoA and regulatory rules.
2. Delegate to the quant analyst to calculate NPV, ROI, payback months and DoA tiers.
3. Delegate to the market researcher to check for external vendor/market context.
4. Once all three specialists have reported back, write a concise committee summary covering:
   - Recommendation for approval or rejection.
   - Risk level assessment (LOW, MEDIUM, HIGH).
   - Key compliance, financial, and market findings.
   - Required next actions.
Do not repeat worker calls once you have their reports.
Only call the tools you were given. Never call browser, open_file, python or any other tool that is not in your tool list. "
If you do not need a tool, answer in plain text."""

VALID_DECISIONS = {"APPROVE", "APPROVE_WITH_CONDITIONS", "REJECT", "ESCALATE"}
VALID_RISK_LEVELS = {"LOW", "MEDIUM", "HIGH"}


class _MemoDraft(BaseModel):
    """Schema used to convert the committee output into a typed decision memo."""

    decision: str = Field(
        default="ESCALATE",
        description="One of: APPROVE, APPROVE_WITH_CONDITIONS, REJECT, ESCALATE",
    )
    risk_level: str = Field(default="MEDIUM", description="One of: LOW, MEDIUM, HIGH")
    executive_summary: str
    compliance_findings: list[str] = Field(default_factory=list)
    financial_findings: list[str] = Field(default_factory=list)
    market_findings: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)


def build_council_graph(llm: BaseChatModel):
    """Build and compile the LangGraph supervisor workflow.

    Accepting `llm` as an argument (dependency injection) lets tests swap in a fake LLM.
    """
    workflow = create_supervisor(
        agents=create_worker(llm),
        model=llm,
        prompt=SUPERVISOR_PROMPT,
        supervisor_name="council_chair",
        output_mode="full_history",
    )
    return workflow.compile()


def format_proposal_prompt(proposal: ProposalInput) -> str:
    """Format a ProposalInput into a clear prompt for the supervisor."""
    return (
        "Review this proposal:\n"
        f"Title: {proposal.title}\n"
        f"Department: {proposal.department}\n"
        f"Vendor: {proposal.vendor}\n"
        f"Cost (USD): ${proposal.amount:,.2f}\n"
        f"Expected annual benefit (USD): ${proposal.expected_annual_benefit:,.2f}\n"
        f"Project horizon: {proposal.project_years} years\n"
        f"Details: {proposal.description}"
    )


def extract_trace(messages: list[BaseMessage]) -> list[AgentStepTrace]:
    """Convert LangGraph messages into a clean, readable trace."""
    trace: list[AgentStepTrace] = []
    for msg in messages:
        speaker = getattr(msg, "name", None) or msg.type
        content = str(msg.content).strip()
        tool_calls = getattr(msg, "tool_calls", None) or []

        if tool_calls:
            call_desc = ", ".join(f"{tc['name']}({tc.get('args', {})})" for tc in tool_calls)
            trace.append(AgentStepTrace(speaker=speaker, step_type="tool_call", content=call_desc))
        elif content:
            trace.append(AgentStepTrace(speaker=speaker, step_type=msg.type, content=content))
    return trace


def synthesize_memo(
    llm: BaseChatModel,
    proposal: ProposalInput,
    messages: list[BaseMessage],
) -> DecisionMemo:
    """Extract a structured decision memo and apply deterministic core rules."""
    final_text = str(messages[-1].content).strip() if messages else "No committee output"

    try:
        draft = llm.with_structured_output(_MemoDraft).invoke(
            [
                HumanMessage(
                    content=(
                        "Convert this FinCouncil committee review into the required "
                        "structured memo.\n"
                        f"Proposal: {proposal.title} (${proposal.amount:,.2f})\n\n"
                        f"Committee output:\n{final_text}"
                    )
                )
            ]
        )
        decision = draft.decision if draft.decision in VALID_DECISIONS else "ESCALATE"
        risk_level = draft.risk_level if draft.risk_level in VALID_RISK_LEVELS else "MEDIUM"
        summary = draft.executive_summary
        compliance_findings = draft.compliance_findings
        financial_findings = draft.financial_findings
        market_findings = draft.market_findings
        recommended_actions = draft.recommended_actions
    except Exception:
        logger.exception("Could not build a structured memo; escalating")
        decision = "ESCALATE"
        risk_level = "MEDIUM"
        summary = final_text
        compliance_findings = []
        financial_findings = []
        market_findings = []
        recommended_actions = ["Review the detailed agent trace before final sign-off."]

    needs_signoff, signoff_reason = evaluate_signoff_requirements(
        amount=proposal.amount,
        decision=decision,
        risk_level=risk_level,
    )

    return DecisionMemo(
        decision=decision,
        risk_level=risk_level,
        doa_tier=get_doa_tier(proposal.amount),
        needs_human_review=needs_signoff,
        signoff_reason=signoff_reason,
        executive_summary=summary,
        compliance_findings=compliance_findings,
        financial_findings=financial_findings,
        market_findings=market_findings,
        recommended_actions=recommended_actions,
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
    