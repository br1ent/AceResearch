"""按模式和阶段从数据库加载 Agent 提示词。"""

from config.database import SessionLocal
from models.agent_prompt import AgentPrompt


class PromptNotConfiguredError(RuntimeError):
    """必需的提示词未配置。"""


def get_prompt(mode: str, stage: str = "system") -> str:
    """读取指定提示词，缺失或空白时返回空字符串。"""
    with SessionLocal() as db:
        prompt = (
            db.query(AgentPrompt)
            .filter(AgentPrompt.mode == mode, AgentPrompt.stage == stage)
            .first()
        )
        return prompt.content if prompt and prompt.content.strip() else ""


def require_prompt(mode: str, stage: str = "system") -> str:
    """读取必需的提示词，缺失时在调用模型前报错。"""
    prompt = get_prompt(mode, stage)
    if not prompt:
        raise PromptNotConfiguredError(f"尚未配置提示词（{mode}/{stage}），请联系管理员")
    return prompt
