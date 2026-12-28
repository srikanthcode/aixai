"""Deterministic financial & profit accounting (never counts estimates as received)."""
from dataclasses import dataclass
from typing import Dict


@dataclass
class FinancialLedger:
    potential_inr: float = 0.0
    quoted_inr: float = 0.0
    pending_inr: float = 0.0
    verified_received_inr: float = 0.0
    refunds_inr: float = 0.0
    operating_expenses_inr: float = 0.0

    def summary(self) -> Dict[str, float]:
        net_revenue = self.verified_received_inr - self.refunds_inr
        net_profit = net_revenue - self.operating_expenses_inr
        return {
            "potential_inr": round(self.potential_inr, 2),
            "quoted_inr": round(self.quoted_inr, 2),
            "pending_inr": round(self.pending_inr, 2),
            "verified_received_inr": round(self.verified_received_inr, 2),
            "refunds_inr": round(self.refunds_inr, 2),
            "operating_expenses_inr": round(self.operating_expenses_inr, 2),
            "net_profit_inr": round(net_profit, 2),
        }
