def evaluate_outcome(success: bool, evidence: str) -> dict:
    return {"verified": bool(success and evidence), "evidence": evidence}
