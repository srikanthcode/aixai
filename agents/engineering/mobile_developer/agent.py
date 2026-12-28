from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-18",
            slug="mobile_developer",
            name="AI Mobile Application Developer",
            department="Engineering",
            role_summary="AI Mobile Application Developer responsible for Engineering operations at Aixphonic.",
            primary_model="st/MiniMaxAI/MiniMax-M2.7:FREE",
            fallback_chain=['st/MiniMaxAI/MiniMax-M2.7:FREE', 'st/deepseek-ai/DeepSeek-V4-Flash-0731-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/coding:free', 'cheaperinference/glyph-cluster', 'cheaperinference/beam-contributor', 'cheaperinference/flint-v1.1'],
            autonomy_level=2,
        ),
        tools=['opencode', 'flutter'],
    )
