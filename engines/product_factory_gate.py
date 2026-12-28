"""Shared Product Factory scoring & quality gate (valid underscore Python module)."""
from typing import Dict, List

PRODUCT_STAGES: List[str] = [
    "Discovered",
    "Validated",
    "Plan",
    "Design",
    "Develop",
    "Test",
    "Review",
    "Deploy",
    "Market",
    "Sell",
    "Support",
    "Improve",
]


def evaluate_opportunity(
    demand_score: float,
    willingness_to_pay: float,
    differentiation: float,
    feasibility: float,
    competition_risk: float,
    compliance_ok: bool = True,
) -> Dict[str, object]:
    if not compliance_ok:
        return {"approved": False, "score": 0.0, "reason": "compliance_violation"}
    weighted = (
        demand_score * 0.30
        + willingness_to_pay * 0.25
        + differentiation * 0.20
        + feasibility * 0.25
        - competition_risk * 0.15
    )
    final_score = round(max(0.0, min(10.0, weighted)), 2)
    return {
        "approved": final_score >= 6.5,
        "score": final_score,
        "stage": "Validated" if final_score >= 6.5 else "Rejected",
    }
