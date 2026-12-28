from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-03",
            slug="market_researcher",
            name="AI Market Research Agent",
            department="Research & Product",
            role_summary="AI Market Research Agent responsible for Research & Product operations at Aixphonic.",
            primary_model="st/zai-org/GLM-5.3-Flash:FREE",
            fallback_chain=['st/zai-org/GLM-5.3-Flash:FREE', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/chat:free', 'cheaperinference/glyph-cluster', 'cheaperinference/beam-contributor', 'cheaperinference/flint-v1.1'],
            autonomy_level=2,
        ),
        tools=['web_search', 'browser'],
    )
