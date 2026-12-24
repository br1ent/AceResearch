"""研究报告使用的来源及引用编号。"""
import json
import re
from urllib.parse import urlsplit

from markdown_it import MarkdownIt

from agents.research.state import ReportReference, ResearchMaterial, SearchResultItem

# MySQL TEXT 最多存储 65535 字节，留出 JSON 列表分隔符余量。
SOURCE_BYTES_LIMIT = 60_000
EXCERPT_LENGTH = 600
_citation = re.compile(r"\[([1-9][0-9]{0,8})\]")
_markdown = MarkdownIt().enable("table")


def report_reference(source: ReportReference) -> ReportReference:
    return ReportReference(index=source["index"], title=source["title"], url=source["url"])


def load_report_references(raw: str | None) -> list[ReportReference] | None:
    """读取新旧报告，详情接口只返回参考文献的基本字段。"""
    if not raw:
        return None
    try:
        sources = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(sources, list):
        return None
    return [
        report_reference(source) for source in sources
        if isinstance(source, dict) and isinstance(source.get("index"), int)
        and isinstance(source.get("title"), str) and isinstance(source.get("url"), str)
    ]


def prepare_sources(results: list[SearchResultItem]) -> list[ResearchMaterial]:
    sources: list[ResearchMaterial] = []
    seen: set[str] = set()
    used_bytes = 2
    for result in results:
        url = result["url"].strip()
        excerpt = result["content"].strip()[:EXCERPT_LENGTH].rstrip()
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None or not excerpt:
            continue
        # 同一网页在不同子任务中可能带有不同的定位片段。
        key = parsed._replace(netloc=parsed.netloc.lower(), fragment="").geturl()
        if key in seen:
            continue
        source = ResearchMaterial(
            index=len(sources) + 1,
            title=result["title"].strip()[:200] or parsed.hostname,
            url=url,
            excerpt=excerpt,
        )
        if result.get("source_type") == "paper_abstract":
            source["source_type"] = "paper_abstract"
        size = len(json.dumps(report_reference(source), ensure_ascii=False).encode("utf-8")) + 2
        if used_bytes + size > SOURCE_BYTES_LIMIT:
            continue
        sources.append(source)
        seen.add(key)
        used_bytes += size
    return sources


def format_sources(sources: list[ResearchMaterial]) -> str:
    return "\n\n".join(
        f"[来源 {source['index']}] {source['title']}\n"
        f"URL：{source['url']}\n"
        f"{'论文摘要' if source.get('source_type') == 'paper_abstract' else '网页检索摘要'}：{source['excerpt']}"
        for source in sources
    )


def citation_ids(report: str) -> set[int]:
    ids: set[int] = set()
    for block in _markdown.parse(report):
        in_link = False
        for token in block.children or []:
            if token.type in {"link_open", "link_close"}:
                in_link = token.type == "link_open"
            elif token.type == "text" and not in_link:
                ids.update(int(number) for number in _citation.findall(token.content))
    return ids
