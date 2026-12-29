""" 
   class DecisionMemo(BaseModel):
   
   decision: Literal["Approved","APPROVE_WITH_CONDITIONS" ,"Rejected","Escalate"] = Field(..., description="The decision made regarding the proposal.")
    risk_level: Literal["LOW", "MEDIUM", "HIGH"] = Field(..., description="The assessed risk level of the proposal.")
    doa_tier: str # (..., description="The delegation of authority (DOA) tier applicable to the proposal") #removed Literal["1","2","3"]
    need_human_review: bool = Field(..., description="Indicates whether the proposal requires human review.")
    executive_summary: str = Field(..., description="A brief executive summary of the proposal and its decision.")
    recommended_action: list[str]= Field(..., description="The recommended action to be taken based on the proposal's evaluation.") #added list[str]
    market_findings:list[str] =  Field(default_factory=list)
    financial_findings:list[str] =Field(default_factory=list)
    compliance_findings:list[str] =Field(default_factory=list)
    
    """