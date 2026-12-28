from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-17",
            slug="seo_specialist",
            name="AI SEO Specialist",
            department="Marketing",
            role_summary="AI SEO Specialist responsible for Marketing operations at Aixphonic.",
            primary_model="st/zai-org/GLM-5.3-Flash:FREE",
            fallback_chain=['st/zai-org/GLM-5.3-Flash:FREE', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/chat:free', 'cheaperinference/glyph-cluster', 'cheaperinference/beam-contributor', 'cheaperinference/flint-v1.1'],
            autonomy_level=2,
        ),
        tools=['web_search', 'analytics'],
    )
