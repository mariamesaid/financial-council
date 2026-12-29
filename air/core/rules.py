"""Deterministic corporate rules."""

DOA_CONTROLLER_THRESHOLD = 25_000.0
DOA_CFO_THRESHOLD = 100_000.0
DEFAULT_DISCOUNT_RATE = 0.1
MAX_PAYBACK_MONTHS = 24.0
MIN_ROI_PERCENTAGE = 20.0


def get_doa_tier(amount: float) -> str:
    """Determine the delegation of authority (DoA) tier from the amount."""
    if amount <= DOA_CONTROLLER_THRESHOLD:
        return "tier1 - department manager"
    if amount <= DOA_CFO_THRESHOLD:
        return "tier2 - chief financial officer"
    return "tier3 - chief executive officer, investment committee"


def compute_financial_metrics(
    amount: float,
    expected_annual_benefit: float,
    project_years: int,
    discount_rate: float = DEFAULT_DISCOUNT_RATE,
) -> dict[str, float | None]:
    """Calculate total benefit, ROI, payback months and NPV."""
    total_benefit = expected_annual_benefit * project_years
    roi = (total_benefit - amount) / amount * 100 if amount != 0 else None
    payback_months = (
        amount / expected_annual_benefit * 12 if expected_annual_benefit > 0 else None
    )
    npv = -amount + sum(
        expected_annual_benefit / (1 + discount_rate) ** year
        for year in range(1, project_years + 1)
    )
    return {
        "total_cost": amount,
        "total_benefit": total_benefit,
        "roi": roi,
        "payback_months": payback_months,
        "npv": npv,
    }


def evaluate_signoff_requirements(
    amount: float, decision: str, risk_level: str
) -> tuple[bool, str]:
    """Return (needs_sign_off, reason)."""
    reasons: list[str] = []
    if amount > DOA_CFO_THRESHOLD:
        reasons.append("Amount exceeds CFO threshold; CEO or Investment Committee sign-off required.")
    if risk_level == "HIGH":
        reasons.append("High risk level; additional review required.")
    if decision in {"REJECT", "ESCALATE"}:
        reasons.append("Decision is reject or escalate; further review required.")

    if not reasons:
        return False, "No additional sign-off required."
    return True, "; ".join(reasons)
