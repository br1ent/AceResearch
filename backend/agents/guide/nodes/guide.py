"""基于研究报告生成导读。"""
import asyncio
import json

from agents.guide.state import GuideState
from config.prompts import require_prompt
from schemas.research.guide import GuideResult
from utils.user_llm import get_chat_llm


async def guide_node(state: GuideState) -> dict[str, GuideResult]:
    system_prompt = require_prompt("guide", "system")

    payload = json.dumps(
        {
            "report": {"title": state["title"], "content": state["content"], "sources": state["sources"]},
            "output_schema": GuideResult.model_json_schema(),
        },
        ensure_ascii=False,
    )
    llm = get_chat_llm(state["user_id"], temperature=0.3, max_tokens=4096, max_retries=0)
    async with asyncio.timeout(30):
        response = await llm.ainvoke([
            ("system", system_prompt),
            ("human", payload),
        ])

    if not isinstance(response.content, str):
        raise ValueError("Guide Agent 未返回文本")
    result = response.content.strip()
    if result.startswith("```") and result.endswith("```"):
        result = result.partition("\n")[2][:-3].strip()
    return {"result": GuideResult.model_validate_json(result)}
