"""Report 模型"""
from datetime import datetime

from sqlalchemy import ForeignKey, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import String, Integer, DateTime

from config.database import Base


class Report(Base):
    """研究报告"""
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="报告ID")
    conversation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, comment="所属对话ID"
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="报告标题")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="报告内容(Markdown)")
    status: Mapped[str] = mapped_column(
        String(20), default="draft", comment="状态: generating / draft / completed / failed"
    )
    reviewer_rewrite_count: Mapped[int] = mapped_column(
        Integer, default=0, comment="Reviewer 触发重写次数"
    )
    review_log: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="审查日志 JSON"
    )
    sources: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="参考文献 JSON：[{index,title,url}]"
    )

    def __repr__(self) -> str:
        return f"<Report {self.id} title={self.title} status={self.status}>"


class ReportGuide(Base):
    """一份报告对应一份学习路线和研究方向。"""
    __tablename__ = "report_guides"

    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), primary_key=True, comment="报告ID"
    )
    result: Mapped[dict] = mapped_column(JSON, nullable=False, comment="学习路线和研究方向")
