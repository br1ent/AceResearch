"""报告导读图的输入与生成结果。"""
from typing import NotRequired, TypedDict

from agents.research.state import ReportReference
from schemas.research.guide import GuideResult


class GuideState(TypedDict):
    user_id: int
    title: str
    content: str
    sources: list[ReportReference]
    result: NotRequired[GuideResult]
