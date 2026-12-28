from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-08",
            slug="email_executive",
            name="AI Email Outreach Agent",
            department="Sales",
            role_summary="AI Email Outreach Agent responsible for Sales operations at Aixphonic.",
            primary_model="st/zai-org/GLM-5.3-Flash:FREE",
            fallback_chain=['st/zai-org/GLM-5.3-Flash:FREE', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/chat:free', 'cheaperinference/glyph-cluster', 'cheaperinference/beam-contributor', 'cheaperinference/flint-v1.1'],
            autonomy_level=2,
        ),
        tools=['gmail', 'crm'],
    )
