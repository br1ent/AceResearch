"""记忆提取节点：提取当前模式的长期偏好"""
import json
from langchain_core.messages import HumanMessage, SystemMessage

from config.agents import get_agent_settings
from config.prompts import get_prompt
from utils.user_llm import get_chat_llm

settings = get_agent_settings()


def extract_memory_node(state: dict) -> dict:
    """根据当前模式和用户发言生成摘要"""
    user_id = state.get("user_id")
    dialogue = state.get("dialogue", "")
    existing_memory = state.get("existing_memory", "")

    if not dialogue or not user_id:
        return {"memory_updated": False, "memory_summary": existing_memory}

    # 加载系统提示词
    system_prompt = get_prompt("memory", "extract")
    if not system_prompt:
        return {"memory_updated": False, "memory_summary": existing_memory}

    # 拼接入参信息
    user_input = json.dumps({
        "mode": state["mode"], "existing_memory": existing_memory, "dialogue": dialogue,
    }, ensure_ascii=False)
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_input),
    ]

    response = get_chat_llm(user_id, temperature=0.2, max_tokens=settings.DEEPSEEK_MAX_TOKENS).invoke(messages)
    text = response.content.strip()

    # 解析 JSON
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    text = text.strip()

    try:
        data = json.loads(text)
        summary = data.get("memory_summary") if isinstance(data, dict) else None
        if isinstance(summary, str) and summary.strip() and summary.strip() != existing_memory:
            return {"memory_updated": True, "memory_summary": summary.strip()[:1000]}
    except json.JSONDecodeError:
        pass

    return {"memory_updated": False, "memory_summary": existing_memory}
