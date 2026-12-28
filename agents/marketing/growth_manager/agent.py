from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-21",
            slug="growth_manager",
            name="AI Analytics and Growth Manager",
            department="Marketing",
            role_summary="AI Analytics and Growth Manager responsible for Marketing operations at Aixphonic.",
            primary_model="st/deepseek-v4.1-flash-free",
            fallback_chain=['gpt-6.3-astra', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/reasoning:free', 'cheaperinference/glyph-cluster', 'cheaperinference/beam-contributor', 'cheaperinference/flint-v1.1'],
            autonomy_level=2,
        ),
        tools=['analytics', 'experiments'],
    )
