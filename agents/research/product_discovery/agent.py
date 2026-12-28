from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-04",
            slug="product_discovery",
            name="AI Product Discovery Agent",
            department="Research & Product",
            role_summary="AI Product Discovery Agent responsible for Research & Product operations at Aixphonic.",
            primary_model="st/deepseek-v4.1-flash-free",
            fallback_chain=['gpt-6.3-astra', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/reasoning:free', 'cheaperinference/glyph-cluster', 'cheaperinference/beam-contributor', 'cheaperinference/flint-v1.1'],
            autonomy_level=2,
        ),
        tools=['web_search', 'score_opportunity'],
    )
