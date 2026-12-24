"""Analyst Agent：汇总分析所有搜索结果"""
from langchain_core.prompts import ChatPromptTemplate

from config.agents import get_agent_settings
from config.prompts import require_prompt
from agents.research.sources import format_sources
from agents.research.state import ResearchState
from utils.user_llm import get_chat_llm
from utils.telemetry import timed

settings = get_agent_settings()


async def analyst_node(state: ResearchState) -> dict:
    """分析节点：综合搜索结果"""
    prompt = ChatPromptTemplate.from_messages([
        ("system", require_prompt("research", "analyst")),
        ("human", "研究主题：{topic}\n\n搜索材料：\n{search_materials}"),
    ])

    chain = prompt | get_chat_llm(
        state["user_id"],
        temperature=settings.DEEPSEEK_TEMPERATURE,
        max_tokens=settings.DEEPSEEK_MAX_TOKENS,
    )
    response = await timed("analyst", chain.ainvoke({
        "topic": state["topic"],
        "search_materials": format_sources(state["search_results"]) or "（无搜索结果）",
    }))

    return {
        "analysis": response.content,
        "status": "analyzing",
        "progress": 60.0,
    }
