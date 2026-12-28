"""Evidence-backed product opportunity scoring engine."""
from dataclasses import dataclass
from typing import Dict


@dataclass
class OpportunityMetrics:
    demand_score: float          # 0-10
    willingness_to_pay: float    # 0-10
    differentiation: float       # 0-10
    feasibility: float           # 0-10
    competition_risk: float      # 0-10 (higher = riskier)
    compliance_ok: bool = True


def score_opportunity(m: OpportunityMetrics) -> Dict[str, object]:
    if not m.compliance_ok:
        return {"approved": False, "score": 0.0, "reason": "compliance_violation"}
    weighted = (
        m.demand_score * 0.30
        + m.willingness_to_pay * 0.25
        + m.differentiation * 0.20
        + m.feasibility * 0.25
        - m.competition_risk * 0.15
    )
    final_score = round(max(0.0, min(10.0, weighted)), 2)
    return {
        "approved": final_score >= 6.5,
        "score": final_score,
        "stage": "Validated" if final_score >= 6.5 else "Rejected",
    }
