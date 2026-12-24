"""Reviewer Agent：审查报告质量及引用编号。"""
import json
from datetime import datetime, timezone

from langchain_core.prompts import ChatPromptTemplate

from agents.research.sources import citation_ids
from agents.research.state import ResearchState
from config.agents import get_agent_settings
from config.prompts import require_prompt
from utils.logger import review_logger
from utils.telemetry import timed
from utils.user_llm import get_chat_llm

settings = get_agent_settings()


def _extract_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.partition("\n")[2][:-3].strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            return None
        try:
            value = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None
    return value if isinstance(value, dict) and isinstance(value.get("passed"), bool) else None


async def reviewer_node(state: ResearchState, *, max_retries: int | None = None) -> dict:
    """保存质量审查结果和无效引用编号，供 Writer 修改。"""
    report = state.get("report_draft", "")
    title = state.get("report_title", "未知标题")
    retries = state.get("reviewer_retries", 0)
    if not report.strip():
        review_logger.error("报告草稿为空，无法审查 | 标题: {}", title)
        return {"status": "failed", "error": "报告草稿为空"}

    sources = state["search_results"]
    available_sources = {source["index"] for source in sources}
    invalid_citations = sorted(citation_ids(report) - available_sources)
    prompt = ChatPromptTemplate.from_messages([
        ("system", require_prompt("research", "reviewer")),
        ("human", "报告标题：{title}\n\n大纲：\n{outline}\n\n报告全文：\n{report}"),
    ])
    chain = prompt | get_chat_llm(state["user_id"], temperature=0.0, max_tokens=1024)
    response = await timed("reviewer", chain.ainvoke({
        "title": title,
        "outline": "\n".join(f"- {section}" for section in state["outline"]),
        "report": report,
    }))
    review = _extract_json(response.content)
    score = None
    scores = {}
    suggestions = ""
    issues = []
    passed = False
    if review is None:
        issues.append("Reviewer 输出无法解析")
    else:
        raw_scores = review.get("scores")
        if isinstance(raw_scores, dict):
            scores = {name: value for name, value in raw_scores.items()
                      if type(value) in {int, float} and 1 <= value <= 10}
        if scores:
            score = round(sum(scores.values()) / len(scores), 1)
        elif type(review.get("score")) in {int, float} and 1 <= review["score"] <= 10:
            score = review["score"]

        raw_issues = review.get("improvements") or review.get("issues") or []
        if isinstance(raw_issues, list):
            issues.extend(issue[:300] for issue in raw_issues[:8] if isinstance(issue, str))
        summary = review.get("summary") or review.get("suggestions")
        if isinstance(summary, str):
            suggestions = summary[:500]
        passed = review["passed"]

    if invalid_citations:
        references = "、".join(f"[{number}]" for number in invalid_citations[:20])
        issues.append(f"找不到对应来源的正文引用 {references}")
        passed = False
    elif review is not None:
        threshold = settings.REVIEWER_PASS_THRESHOLD
        if score is not None and threshold > 0 and score >= threshold:
            passed = True

    history = [*state.get("review_history", []), {
        "attempt": retries + 1,
        "passed": passed,
        "score": score,
        "scores": scores or None,
        "issues": issues,
        "suggestions": suggestions,
        "invalid_citations": invalid_citations,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }]
    result = {"review_score": score, "review_history": history}
    retry_limit = settings.REVIEWER_MAX_RETRIES if max_retries is None else max_retries
    review_logger.info("第 {} 次审查 | 通过: {} | 标题: {}", retries + 1, passed, title)
    if not passed and retries < retry_limit:
        return {
            **result,
            "reviewer_retries": retries + 1,
            "status": "reviewing",
            "progress": 85.0,
            "reviewer_feedback": "\n".join([*issues, suggestions]).strip(),
        }
    return {**result, "final_report": report, "status": "completed", "progress": 100.0}
