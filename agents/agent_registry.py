from agents.base.base_agent import AgentIdentity, BaseAIEmployee

EXECUTIVE_CHAIN = [
    "gpt-6.3-astra",
    "st/deepseek-v4.1-flash-free",
    "cheaperinference/nemotron-3.5-lightning-free",
    "auto/reasoning:free",
    "cheaperinference/glyph-cluster",
    "cheaperinference/beam-contributor",
    "cheaperinference/flint-v1.1",
]
ENGINEERING_CHAIN = [
    "st/MiniMaxAI/MiniMax-M2.7:FREE",
    "st/deepseek-ai/DeepSeek-V4-Flash-0731-free",
    "cheaperinference/nemotron-3.5-lightning-free",
    "auto/coding:free",
    "cheaperinference/glyph-cluster",
    "cheaperinference/beam-contributor",
    "cheaperinference/flint-v1.1",
]
RESEARCH_COMM_CHAIN = [
    "st/zai-org/GLM-5.3-Flash:FREE",
    "st/deepseek-v4.1-flash-free",
    "cheaperinference/nemotron-3.5-lightning-free",
    "auto/chat:free",
    "cheaperinference/glyph-cluster",
    "cheaperinference/beam-contributor",
    "cheaperinference/flint-v1.1",
]
SECURITY_QA_CHAIN = [
    "st/deepseek-ai/DeepSeek-V4-Flash-0731-free",
    "st/deepseek-v4.1-flash-free",
    "cheaperinference/nemotron-3.5-lightning-free",
    "auto/reasoning:free",
]

EMPLOYEE_SPECS = [
    ("emp-01", "executive", "ai_ceo", "AI Executive & Business Strategy Agent", "Executive", "gpt-6.3-astra", EXECUTIVE_CHAIN, 3, ["plan", "delegate", "report"]),
    ("emp-02", "executive", "project_manager", "AI Project Manager Agent", "Executive", "gpt-6.3-astra", EXECUTIVE_CHAIN, 3, ["task_graph", "schedule", "track"]),
    ("emp-03", "research", "market_researcher", "AI Market Research Agent", "Research & Product", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["web_search", "browser"]),
    ("emp-04", "research", "product_discovery", "AI Product Discovery Agent", "Research & Product", "st/deepseek-v4.1-flash-free", EXECUTIVE_CHAIN, 2, ["web_search", "score_opportunity"]),
    ("emp-05", "research", "competitor_analyst", "AI Competitor Analysis Agent", "Research & Product", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["web_search", "browser"]),
    ("emp-06", "sales", "lead_generator", "AI Lead Generation Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["crm", "web_search"]),
    ("emp-07", "sales", "sales_executive", "AI Sales and Negotiation Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["crm", "quote"]),
    ("emp-08", "sales", "email_executive", "AI Email Outreach Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["gmail", "crm"]),
    ("emp-09", "sales", "voice_executive", "AI Voice Communication Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["voice_tts", "voice_stt"]),
    ("emp-10", "engineering", "ui_ux_designer", "AI UI/UX Designer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, ["opencode", "browser"]),
    ("emp-11", "engineering", "frontend_developer", "AI Frontend Developer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, ["opencode", "git"]),
    ("emp-12", "engineering", "backend_developer", "AI Backend Developer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, ["opencode", "git", "db"]),
    ("emp-13", "engineering", "qa_engineer", "AI QA and Testing Engineer", "Engineering", "st/deepseek-ai/DeepSeek-V4-Flash-0731-free", SECURITY_QA_CHAIN, 2, ["pytest", "playwright"]),
    ("emp-14", "engineering", "devops_engineer", "AI DevOps and Deployment Engineer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, ["vercel", "render", "dns"]),
    ("emp-15", "support", "customer_support", "AI Customer Support Engineer", "Support", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["gmail", "crm"]),
    ("emp-16", "marketing", "digital_marketer", "AI Digital Marketing Executive", "Marketing", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["social", "analytics"]),
    ("emp-17", "marketing", "seo_specialist", "AI SEO Specialist", "Marketing", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, ["web_search", "analytics"]),
    ("emp-18", "engineering", "mobile_developer", "AI Mobile Application Developer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, ["opencode", "flutter"]),
    ("emp-19", "finance", "finance_manager", "AI Finance and Revenue Analyst", "Finance", "st/deepseek-v4.1-flash-free", EXECUTIVE_CHAIN, 2, ["razorpay", "ledger"]),
    ("emp-20", "security", "security_engineer", "AI Security and Compliance Engineer", "Security", "st/deepseek-ai/DeepSeek-V4-Flash-0731-free", SECURITY_QA_CHAIN, 2, ["audit", "scanner"]),
    ("emp-21", "marketing", "growth_manager", "AI Analytics and Growth Manager", "Marketing", "st/deepseek-v4.1-flash-free", EXECUTIVE_CHAIN, 2, ["analytics", "experiments"]),
    ("emp-22", "support", "it_administrator", "AI Monitoring and IT Administrator", "Support", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, ["health", "vm_worker"]),
]


def get_all_employees():
    return [
        BaseAIEmployee(
            AgentIdentity(
                employee_id=emp_id,
                slug=slug,
                name=name,
                department=dept,
                role_summary=f"{name} in {dept}",
                primary_model=model,
                fallback_chain=chain,
                autonomy_level=level,
            ),
            tools=tools,
        )
        for emp_id, folder_dept, slug, name, dept, model, chain, level, tools in EMPLOYEE_SPECS
    ]
