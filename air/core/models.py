from typing import Literal
from pydantic import BaseModel, Field

class ProposalInput(BaseModel):
    """Input model for proposal requests."""
    title: str = Field(..., description="The title of the proposal.")
    department: str = Field(..., description="The department to which the proposal belongs.")
    vendor: str = Field(..., description="The vendor associated with the proposal.")
    amount: float = Field(..., description="The amount requested in the proposal.")
    expected_annual_benefit: float = Field(..., description="The expected annual benefit from the proposal.")
    description: str = Field(..., description="A detailed description of the proposal.")
    project_years:int =Field(..., description="number of years for project horizon")
    
    
class FinancialMetrics(BaseModel):
    """determines the financial metrics for a proposal."""
    total_cost: float = Field(..., description="The total cost associated with the proposal.")
    total_benefit: float = Field(..., description="The total benefit expected from the proposal.")
    roi: float = Field(..., description="The return on investment (ROI) calculated for the proposal.")
    PayBack_Months: float = Field(..., description="The number of months required to pay back the investment.")
    npv: float = Field(..., description="The net present value (NPV) calculated for the proposal.")
    

class DecisionMemo(BaseModel):
    """ structured for decision memo."""
    decision: Literal["APPROVE", "APPROVE_WITH_CONDITIONS", "REJECT", "ESCALATE"]
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    doa_tier: str
    needs_human_review: bool
    signoff_reason: str
    executive_summary: str
    compliance_findings: list[str] = Field(default_factory=list)
    financial_findings: list[str] = Field(default_factory=list)
    market_findings: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)


class AgentStepTrace(BaseModel):
    """ human-readable trace of the agent's steps and decisions."""
    
    speaker: str = Field(..., description="The speaker or agent responsible for the step.")
    step_type: Literal["human", "ai", "tool", "system", "tool_call"] #added ["human", "ai", "tool", "system", "tool_call"]
    content: str #removed Field(..., description="The content or details of the step taken by the agent.")
    
class CouncilResult(BaseModel):
    """ complete output returned by ai for council proposal."""
    proposal: ProposalInput  #altered proposal_input to proposal
    memo: DecisionMemo
    trace: list[AgentStepTrace] = Field(default_factory=list)
    run_id: str | None= None
    
    
    