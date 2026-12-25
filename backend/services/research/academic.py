"""OpenAlex 论文检索与基于检索结果的简短推荐。"""
import asyncio
import json
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel

from config.agents import get_agent_settings
from config.prompts import get_prompt
from utils.logger import logger
from utils.user_llm import get_chat_llm, get_effective_keys

PAPER_LIMIT = 5


class AcademicPaper(BaseModel):
    openalex_id: str = ""
    doi: str = ""
    title: str
    authors: list[str]
    year: int | None
    abstract: str
    url: str
    recommendation: str = ""


def _paper_from_work(work: dict) -> AcademicPaper:
    index = work.get("abstract_inverted_index") or {}
    words = sorted((position, word) for word, positions in index.items() for position in positions)
    abstract = " ".join(word for _, word in words)

    authors = [
        (authorship.get("author") or {}).get("display_name") or authorship.get("raw_author_name")
        for authorship in (work.get("authorships") or [])
    ]
    location = work.get("primary_location") or {}
    url = ""
    for candidate in (work.get("doi"), location.get("landing_page_url"), work.get("id")):
        if candidate:
            try:
                parsed = urlsplit(candidate)
            except ValueError:
                continue
            if parsed.scheme in {"http", "https"} and parsed.hostname and not parsed.username:
                url = candidate
                break

    return AcademicPaper(
        openalex_id=work.get("id") or "",
        doi=work.get("doi") or "",
        title=work.get("title") or "未提供标题",
        authors=[author for author in authors if author],
        year=work.get("publication_year"),
        abstract=abstract,
        url=url,
    )


async def search_papers(query: str, start_year: int | None = None, end_year: int | None = None) -> list[AcademicPaper]:
    params = {
        "search": query,
        "filter": "type:article|conference-paper|preprint|review",
        "per_page": PAPER_LIMIT,
        "select": "id,doi,title,publication_year,authorships,abstract_inverted_index,primary_location",
    }
    if start_year:
        params["filter"] += f",from_publication_date:{start_year:04d}-01-01"
    if end_year:
        params["filter"] += f",to_publication_date:{end_year:04d}-12-31"
    settings = get_agent_settings()
    api_key = settings.OPENALEX_API_KEY
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else None
    async with asyncio.timeout(8), httpx.AsyncClient(base_url=settings.OPENALEX_BASE_URL) as client:
        response = await client.get("/works", params=params, headers=headers)
        response.raise_for_status()
        works = response.json()["results"]
    return [_paper_from_work(work) for work in works[:PAPER_LIMIT]]


async def add_recommendations(query: str, papers: list[AcademicPaper], user_id: int) -> None:
    if not papers:
        return

    try:
        if not get_effective_keys(user_id)[0]:
            return
        prompt = get_prompt("research", "academic_recommendation")
        if not prompt:
            return
        materials = {
            "query": query,
            "papers": [
                {"number": number, "title": paper.title, "abstract": paper.abstract}
                for number, paper in enumerate(papers, 1)
            ],
        }
        async with asyncio.timeout(12):
            response = await get_chat_llm(user_id, temperature=0.2, max_tokens=600).ainvoke([
                ("system", prompt),
                ("human", json.dumps(materials, ensure_ascii=False)),
            ])
        content = response.content.strip()
        if content.startswith("```") and content.endswith("```"):
            content = content.partition("\n")[2][:-3].strip()
        reasons = json.loads(content)
        if isinstance(reasons, dict):
            for number, paper in enumerate(papers, 1):
                reason = reasons.get(str(number))
                if isinstance(reason, str):
                    paper.recommendation = reason.strip()[:200]
    except Exception as exc:
        logger.warning("学术论文推荐理由生成失败 | {}", type(exc).__name__)
