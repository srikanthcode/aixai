from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-01",
            slug="ai_ceo",
            name="AI Executive & Business Strategy Agent",
            department="Executive",
            role_summary="AI Executive & Business Strategy Agent responsible for Executive operations at Aixphonic.",
            primary_model="gpt-6.3-astra",
            fallback_chain=['gpt-6.3-astra', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/reasoning:free', 'cheaperinference/glyph-cluster', 'cheaperinference/beam-contributor', 'cheaperinference/flint-v1.1'],
            autonomy_level=3,
        ),
        tools=['plan', 'delegate', 'report'],
    )
