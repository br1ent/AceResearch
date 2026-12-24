"""研究完成后 LLM 自动生成总结"""
from config.prompts import require_prompt
from utils.user_llm import get_chat_llm
from utils.telemetry import timed


async def summarize_report(title: str, outline: list, content: str, user_id: int = 0) -> str:
    """让 LLM 自动总结本次研究做了什么、写了什么"""
    try:
        system_prompt = require_prompt("research", "summarizer")
        outline_text = "\n".join(f"- {section}" for section in outline)
        report_context = (
            f"报告标题：{title}\n\n"
            f"大纲：\n{outline_text}\n\n"
            f"报告内容（摘要）：{content[:2000]}"
        )
        llm = get_chat_llm(user_id, temperature=0.3, max_tokens=512)
        response = await timed("summarizer", llm.ainvoke([
            ("system", system_prompt),
            ("human", report_context),
        ]))
        return response.content.strip()
    except Exception:
        return (
            f"📄 研究报告已生成\n\n"
            f"标题：{title}\n"
            f"本次研究已全部完成，报告已保存到「我的报告」页面。"
        )
