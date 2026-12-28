from agents.base.base_agent import AgentIdentity, BaseAIEmployee


def create_agent() -> BaseAIEmployee:
    return BaseAIEmployee(
        AgentIdentity(
            employee_id="emp-20",
            slug="security_engineer",
            name="AI Security and Compliance Engineer",
            department="Security",
            role_summary="AI Security and Compliance Engineer responsible for Security operations at Aixphonic.",
            primary_model="st/deepseek-ai/DeepSeek-V4-Flash-0731-free",
            fallback_chain=['st/deepseek-ai/DeepSeek-V4-Flash-0731-free', 'st/deepseek-v4.1-flash-free', 'cheaperinference/nemotron-3.5-lightning-free', 'auto/reasoning:free'],
            autonomy_level=2,
        ),
        tools=['audit', 'scanner'],
    )
