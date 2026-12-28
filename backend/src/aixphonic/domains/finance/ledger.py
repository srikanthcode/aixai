"""Authoritative integer-paise / Decimal financial ledger (zero float rounding error)."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict


def to_paise(amount_inr: Decimal | str | int | float) -> int:
    dec = Decimal(str(amount_inr)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(dec * 100)


def from_paise(paise: int) -> str:
    return f"{(Decimal(paise) / Decimal(100)):.2f}"


@dataclass
class AuthoritativeFinancialLedger:
    potential_paise: int = 0
    quoted_paise: int = 0
    pending_paise: int = 0
    verified_received_paise: int = 0
    refunds_paise: int = 0
    operating_expenses_paise: int = 0

    def record_verified_payment(self, amount_inr: Decimal | str | int | float) -> int:
        paise = to_paise(amount_inr)
        if paise < 0:
            raise ValueError("Verified payment amount cannot be negative")
        self.verified_received_paise += paise
        return self.verified_received_paise

    def record_expense(self, amount_inr: Decimal | str | int | float) -> int:
        paise = to_paise(amount_inr)
        if paise < 0:
            raise ValueError("Expense amount cannot be negative")
        self.operating_expenses_paise += paise
        return self.operating_expenses_paise

    def summary(self) -> Dict[str, object]:
        net_revenue_paise = self.verified_received_paise - self.refunds_paise
        net_profit_paise = net_revenue_paise - self.operating_expenses_paise
        return {
            "currency": "INR",
            "potential_inr": from_paise(self.potential_paise),
            "quoted_inr": from_paise(self.quoted_paise),
            "pending_inr": from_paise(self.pending_paise),
            "verified_received_inr": from_paise(self.verified_received_paise),
            "refunds_inr": from_paise(self.refunds_paise),
            "operating_expenses_inr": from_paise(self.operating_expenses_paise),
            "net_profit_inr": from_paise(net_profit_paise),
            "verified_received_paise": self.verified_received_paise,
            "net_profit_paise": net_profit_paise,
        }
