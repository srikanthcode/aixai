"""Autonomous Product Factory state machine."""
from typing import List

PRODUCT_PIPELINE: List[str] = [
    "Research",
    "Validate",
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


class ProductFactoryPipeline:
    def __init__(self, product_name: str):
        self.product_name = product_name
        self.stage_index = 0
        self.build_verified = False
        self.tests_passed = False

    @property
    def current_stage(self) -> str:
        return PRODUCT_PIPELINE[self.stage_index]

    def advance(self) -> str:
        next_idx = self.stage_index + 1
        if next_idx >= len(PRODUCT_PIPELINE):
            return self.current_stage
        next_stage = PRODUCT_PIPELINE[next_idx]
        if next_stage in {"Review", "Deploy"} and not (self.build_verified and self.tests_passed):
            raise RuntimeError("Cannot advance to Review/Deploy without verified build and passing tests.")
        self.stage_index = next_idx
        return self.current_stage
