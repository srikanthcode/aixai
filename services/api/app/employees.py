from dataclasses import dataclass, field
from typing import List


@dataclass
class AIEmployee:
    id: str
    name: str
    department: str
    primary_model: str
    fallback_chain: List[str]
    autonomy_level: int = 2
    status: str = "idle"
    tools: List[str] = field(default_factory=list)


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

EMPLOYEES: List[AIEmployee] = [
    # Executive
    AIEmployee("emp-01", "AI Executive & Business Strategy Agent", "Executive", "gpt-6.3-astra", EXECUTIVE_CHAIN, 3, tools=["plan", "delegate", "report"]),
    AIEmployee("emp-02", "AI Project Manager Agent", "Executive", "gpt-6.3-astra", EXECUTIVE_CHAIN, 3, tools=["task_graph", "schedule", "track"]),
    # Research & Product
    AIEmployee("emp-03", "AI Market Research Agent", "Research & Product", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["web_search", "browser"]),
    AIEmployee("emp-04", "AI Product Discovery Agent", "Research & Product", "st/deepseek-v4.1-flash-free", EXECUTIVE_CHAIN, 2, tools=["web_search", "score_opportunity"]),
    AIEmployee("emp-05", "AI Competitor Analysis Agent", "Research & Product", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["web_search", "browser"]),
    # Sales
    AIEmployee("emp-06", "AI Lead Generation Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["crm", "web_search"]),
    AIEmployee("emp-07", "AI Sales and Negotiation Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["crm", "quote"]),
    AIEmployee("emp-08", "AI Email Outreach Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["gmail", "crm"]),
    AIEmployee("emp-09", "AI Voice Communication Agent", "Sales", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["voice_tts", "voice_stt"]),
    # Engineering
    AIEmployee("emp-10", "AI UI/UX Designer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, tools=["opencode", "browser"]),
    AIEmployee("emp-11", "AI Frontend Developer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, tools=["opencode", "git"]),
    AIEmployee("emp-12", "AI Backend Developer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, tools=["opencode", "git", "db"]),
    AIEmployee("emp-13", "AI QA and Testing Engineer", "Engineering", "st/deepseek-ai/DeepSeek-V4-Flash-0731-free", SECURITY_QA_CHAIN, 2, tools=["pytest", "playwright"]),
    AIEmployee("emp-14", "AI DevOps and Deployment Engineer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, tools=["vercel", "render", "dns"]),
    AIEmployee("emp-15", "AI Customer Support Engineer", "Engineering", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["gmail", "crm"]),
    AIEmployee("emp-16", "AI Digital Marketing Executive", "Engineering", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["social", "analytics"]),
    AIEmployee("emp-17", "AI SEO Specialist", "Engineering", "st/zai-org/GLM-5.3-Flash:FREE", RESEARCH_COMM_CHAIN, 2, tools=["web_search", "analytics"]),
    AIEmployee("emp-18", "AI Mobile Application Developer", "Engineering", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, tools=["opencode", "flutter"]),
    # Finance, Security & Growth
    AIEmployee("emp-19", "AI Finance and Revenue Analyst", "Finance, Security & Growth", "st/deepseek-v4.1-flash-free", EXECUTIVE_CHAIN, 2, tools=["razorpay", "ledger"]),
    AIEmployee("emp-20", "AI Security and Compliance Engineer", "Finance, Security & Growth", "st/deepseek-ai/DeepSeek-V4-Flash-0731-free", SECURITY_QA_CHAIN, 2, tools=["audit", "scanner"]),
    AIEmployee("emp-21", "AI Analytics and Growth Manager", "Finance, Security & Growth", "st/deepseek-v4.1-flash-free", EXECUTIVE_CHAIN, 2, tools=["analytics", "experiments"]),
    AIEmployee("emp-22", "AI Monitoring and IT Administrator", "Finance, Security & Growth", "st/MiniMaxAI/MiniMax-M2.7:FREE", ENGINEERING_CHAIN, 2, tools=["health", "vm_worker"]),
]
