from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-13",
            slug="qa_engineer",
            name="AI QA and Testing Engineer",
            department="Engineering",
            role_summary="AI QA and Testing Engineer responsible for Engineering operations at Aixphonic.",
            primary_model="st/deepseek-ai/DeepSeek-V4-Flash-0731-free",
            fallback_chain=['st/deepseek-ai/DeepSeek-V4-Flash-0731-free', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/reasoning:free'],
            autonomy_level=2,
        ),
        tools=['pytest', 'playwright'],
    )
