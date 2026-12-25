"""Agent 工具：时间、搜索"""
from contextvars import ContextVar
from datetime import datetime, timezone, timedelta

import json

import httpx
from langchain_core.tools import tool

from config.agents import get_agent_settings

settings = get_agent_settings()

# 中国时区 UTC+8
_CN_TZ = timezone(timedelta(hours=8))


@tool
def get_current_time() -> str:
    """获取当前中国时间（北京时间）。当用户询问时间、日期、今天几号等问题时使用。"""
    return datetime.now(_CN_TZ).strftime("%Y-%m-%d %H:%M:%S")


@tool
def web_search(query: str) -> str:
    """联网搜索获取最新信息。当用户询问新闻、实时信息、需要最新数据的问题时使用。

    Args:
        query: 搜索关键词
    """
    try:
        from langchain_community.tools.tavily_search import TavilySearchResults
        tool = TavilySearchResults(
            tavily_api_key=settings.TAVILY_API_KEY,
            max_results=3,
        )
        results = tool.invoke(query)
        if isinstance(results, list):
            lines = []
            for i, r in enumerate(results, 1):
                if isinstance(r, dict):
                    title = r.get("title", "无标题")
                    url = r.get("url", "")
                    content = r.get("content", "")[:300]
                else:
                    content = str(r)[:300]
                    title = content[:50]
                    url = ""
                lines.append(f"{i}. **{title}**\n   {url}\n   {content}")
            return "\n\n".join(lines) if lines else "未找到相关结果"
        return str(results)[:1000]
    except Exception as e:
        return f"搜索失败：{e}"


def paper_search_tool(user_id: int):
    from services.research.academic import add_recommendations, search_papers

    @tool(response_format="content_and_artifact")
    async def find_papers(query: str, start_year: int | None = None, end_year: int | None = None):
        """检索学术论文。query 使用主题关键词。按用户指定的起止年份过滤，单一年份传相同值。"""
        papers = await search_papers(query, start_year, end_year)
        await add_recommendations(query, papers, user_id)
        records = [paper.model_dump() for paper in papers]
        return json.dumps(records, ensure_ascii=False), records

    return find_papers


CHAT_TOOLS = [get_current_time, web_search]

# 知识库模式额外工具（按需绑定）
@tool
def search_knowledge_base(query: str) -> str:
    """在用户上传的个人文档中搜索相关内容。当用户提问时，你必须优先使用这个工具来从文档中查找信息来回答。适用于任何用户提问，尤其是涉及文档内容的问题。

    Args:
        query: 搜索关键词或问题，用自然语言描述你想查找的内容
    """
    from services.knowledge_base.retrieval_service import search_knowledge
    return search_knowledge(_current_user_id.get(), query)


_current_user_id = ContextVar("knowledge_user_id", default=0)
KB_TOOLS = [search_knowledge_base]
