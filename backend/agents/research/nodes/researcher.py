"""Researcher Agent：并行检索网页和学术论文。"""
import asyncio
import time
from typing import List
from urllib.parse import urlsplit

from langchain_community.tools.tavily_search import TavilySearchResults

from agents.research.sources import prepare_sources
from config.agents import get_agent_settings
from agents.research.state import ResearchState, ResearchSubtask, SearchResultItem
from services.research.academic import search_papers
from utils.telemetry import record
from utils.logger import logger

settings = get_agent_settings()

tavily = TavilySearchResults(
    tavily_api_key=settings.TAVILY_API_KEY,
    max_results=settings.RESEARCHER_MAX_RESULTS,
) if settings.TAVILY_API_KEY else None

# 全局并发上限：限制同时发往 Tavily 的请求数（跨并发研究任务共享）
_sem = asyncio.Semaphore(settings.RESEARCHER_MAX_CONCURRENCY)


class InsufficientSourcesError(Exception):
    """可用来源不足：显式失败而非返回残缺报告。"""


async def _search_one(subtask: ResearchSubtask) -> List[SearchResultItem]:
    """搜索单个子任务：受全局 Semaphore 限流，单路超时/异常降级为空列表。"""
    if tavily is None:
        return []
    async with _sem:
        start = time.perf_counter()
        try:
            results = await asyncio.wait_for(
                tavily.ainvoke({"query": subtask["description"]}),
                timeout=settings.RESEARCHER_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            record("researcher_source", source=subtask["id"], status="timeout",
                   latency_ms=(time.perf_counter() - start) * 1000.0)
            return []
        except Exception as e:
            record("researcher_source", source=subtask["id"], status="error",
                   error=str(e)[:100], latency_ms=(time.perf_counter() - start) * 1000.0)
            return []

        latency_ms = (time.perf_counter() - start) * 1000.0
        if isinstance(results, str):
            record("researcher_source", source=subtask["id"], status="ok", n=1, latency_ms=latency_ms)
            return [SearchResultItem(title=subtask["description"], url="", content=results[:500], score=0.0)]
        items = []
        for r in results:
            if isinstance(r, dict):
                items.append(SearchResultItem(
                    title=r.get("title") or "",
                    url=r.get("url") or "",
                    content=r.get("content") or "",
                    score=r.get("score", 0.0),
                ))
            else:
                items.append(SearchResultItem(
                    title=str(r)[:100],
                    url="",
                    content=str(r)[:500],
                    score=0.0,
                ))
        record("researcher_source", source=subtask["id"], status="ok", n=len(items), latency_ms=latency_ms)
        return items


async def _search_academic(topic: str) -> list[SearchResultItem]:
    start = time.perf_counter()
    try:
        papers = await search_papers(topic.strip()[:300])
    except Exception as exc:
        record("researcher_source", source="openalex", status="error", error=type(exc).__name__,
               latency_ms=(time.perf_counter() - start) * 1000.0)
        return []
    results = [
        SearchResultItem(title=paper.title, url=paper.url, content=paper.abstract,
                         score=0.0, source_type="paper_abstract")
        for paper in papers
        if paper.url and paper.abstract and urlsplit(paper.url).hostname != "openalex.org"
    ]
    record("researcher_source", source="openalex", status="ok", n=len(results),
           latency_ms=(time.perf_counter() - start) * 1000.0)
    return results


async def researcher_node(state: ResearchState) -> dict:
    """并行检索两个来源，合并成同一份报告来源表。"""
    subtasks = state["subtasks"]

    start = time.perf_counter()
    academic_results, *results_list = await asyncio.gather(
        _search_academic(state["topic"]), *(_search_one(subtask) for subtask in subtasks)
    )
    latency_ms = (time.perf_counter() - start) * 1000.0

    all_results = list(academic_results)
    for subtask, results in zip(subtasks, results_list):
        subtask["status"] = "completed" if results else "failed"
        all_results.extend(results)

    n_ok = sum(1 for r in results_list if r)
    sources = prepare_sources(all_results)
    record("researcher", latency_ms=latency_ms,
           n_results=len(all_results), n_subtasks=len(subtasks),
           failed_subtasks=len(subtasks) - n_ok, n_academic_results=len(academic_results))
    logger.info(
        "{} 完成 | {}s | {} 结果 / {} 子任务（{} 成功）",
        "researcher",
        round(latency_ms / 1000.0, 1),
        len(all_results),
        len(subtasks),
        n_ok,
        node="researcher",
        latency_ms=round(latency_ms, 3),
        n_results=len(all_results),
        n_subtasks=len(subtasks),
        n_ok=n_ok,
    )

    # 兜底：可用来源低于阈值时显式失败，避免把残缺结果交给下游
    if len(sources) < settings.RESEARCHER_MIN_SOURCES:
        raise InsufficientSourcesError(
            f"合并后只有 {len(sources)} 条可用来源，至少需要 {settings.RESEARCHER_MIN_SOURCES} 条"
        )

    return {
        "search_results": sources,
        "subtasks": subtasks,
        "status": "searching",
        "progress": 40.0,
    }
