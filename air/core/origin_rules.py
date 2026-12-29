""" deterministic rules for corporate rules"""

from ast import Dict


DOA_CONTROLLER_THRESHOLD = 25_000.0
DOA_CFO_THRESHOLD = 100_000.0
DEFAULT_DICOUNT_RATE = 0.1
MAX_PAYBACK_MONTHS = 24.0
MIN_ROI_PERCENTAGE = 20.0

def get_doa_tier(amount: float) -> str:
    """Determine the delegation of authority (DOA) tier based on the proposal amount."""
    if amount <= DOA_CONTROLLER_THRESHOLD:
        return "tier1 -departement manager"
    elif amount <= DOA_CFO_THRESHOLD:
        return "tier2 -chief financial officer"
    else:
        return "tier3 -chief executive officer, investment committee"
    
    
def compute_financial_metrics(amount:float,expected_annual_benefit:float,project_years:int, discount_rate:float= DEFAULT_DICOUNT_RATE) ->Dict(str,float| bool |None):
    """ calculate total benefit,net benefit, roi , payback  months and npv for a proposal. """
    total_benefit = expected_annual_benefit * project_years
    net_benefit = total_benefit - amount
    roi = (net_benefit / amount) * 100 if amount != 0 else None
    if expected_annual_benefit >0:
        payback_months = amount / expected_annual_benefit * 12
    else:
        payback_months = None
        
    npv = -amount+ sum(expected_annual_benefit / ((1 + discount_rate) ** year) for year in range(1, project_years + 1))
    return {
        "total_cost": amount,
        "total_benefit": total_benefit,
        "roi": roi,
        "payback_months": payback_months,
        "npv": npv
    }
    
def evaluate_signoff_requirements(amount:float,decision:str,risk_level:str) ->tuple[str,bool]:
    """ determine the deterministic sign-off requirements based on amount, decision, and risk level."""
    reason:list[str] = []
    if amount > DOA_CFO_THRESHOLD:
        reason.append("Amount exceeds CFO threshold, requires CEO or Investment Committee sign-off.")
        
    if risk_level == "High":
        reason.append("High risk level, requires additional review and sign-off.")
        
    if decision in {"rejected","escalated"}:
        reason.append("Decision is rejected or escalated, requires further review.")
        
    if not reason:
        return "No additional sign-off required.", False
    return True,";" .join
    
        
        