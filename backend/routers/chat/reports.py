"""报告路由"""
import json

from fastapi import APIRouter, Depends, HTTPException
from openai import OpenAIError
from redis.exceptions import RedisError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from agents.guide.graph import guide_graph
from agents.guide.nodes.guide import GuidePromptNotConfiguredError
from agents.research.sources import load_report_references
from config.database import get_db
from models.chat import Conversation
from models.project import Report, ReportGuide
from models.user import User
from utils.auth import get_current_user
from utils.logger import logger
from utils.redis import get_redis
from utils.user_llm import require_deepseek_key

router = APIRouter(prefix="/api/reports", tags=["报告"])


def _get_owned_report(db: Session, report_id: int, user_id: int) -> Report:
    report = (
        db.query(Report)
        .join(Conversation, Report.conversation_id == Conversation.id)
        .filter(Report.id == report_id, Conversation.user_id == user_id)
        .first()
    )
    if report is None:
        raise HTTPException(status_code=404, detail="报告不存在")
    return report


@router.get("")
def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取用户的所有报告"""
    from models.plaza import ReportShare
    reports = (
        db.query(Report)
        .join(Conversation, Report.conversation_id == Conversation.id)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Report.create_at.desc())
        .all()
    )
    shared_map = {
        s.report_id: s.id
        for s in db.query(ReportShare).filter(ReportShare.report_id.in_([r.id for r in reports])).all()
    } if reports else {}
    return {
        "success": True,
        "data": [
            {
                "id": r.id,
                "title": r.title,
                "status": r.status,
                "reviewer_rewrite_count": r.reviewer_rewrite_count,
                "created_at": r.create_at.isoformat() if r.create_at else None,
                "shared": r.id in shared_map,
                "share_id": shared_map.get(r.id),
            }
            for r in reports
        ],
    }


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除报告"""
    report = _get_owned_report(db, report_id, current_user.id)
    from models.plaza import ReportLike, ReportShare
    share = db.query(ReportShare).filter(ReportShare.report_id == report.id).first()
    if share:
        db.query(ReportLike).filter(ReportLike.share_id == share.id).delete()
        db.delete(share)
    db.delete(report)
    db.commit()
    return {"success": True, "message": "报告已删除"}


@router.get("/{report_id}")
def get_report_detail(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取报告详情"""
    report = _get_owned_report(db, report_id, current_user.id)
    guide = db.get(ReportGuide, report_id)

    review_log = None
    if report.review_log:
        try:
            entries = json.loads(report.review_log)
            if isinstance(entries, list):
                fields = {"attempt", "passed", "score", "scores", "issues", "suggestions", "invalid_citations", "timestamp"}
                review_log = [
                    {key: value for key, value in entry.items() if key in fields}
                    for entry in entries if isinstance(entry, dict)
                ]
        except json.JSONDecodeError:
            pass

    return {
        "success": True,
        "data": {
            "id": report.id,
            "title": report.title,
            "content": report.content,
            "status": report.status,
            "reviewer_rewrite_count": report.reviewer_rewrite_count,
            "review_log": review_log,
            "sources": load_report_references(report.sources),
            "guide": guide.result if guide else None,
            "created_at": report.create_at.isoformat() if report.create_at else None,
        },
    }


@router.post("/{report_id}/guide")
async def create_report_guide(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """按需生成学习路线与研究方向，或返回该报告的已有结果。"""
    user_id = current_user.id
    report = _get_owned_report(db, report_id, user_id)
    if report.status != "completed":
        raise HTTPException(status_code=409, detail="报告完成后可生成导读")
    existing = db.get(ReportGuide, report_id)
    if existing:
        return {"success": True, "data": existing.result}
    require_deepseek_key(user_id)
    db.rollback()

    lock = get_redis().lock(f"report_guide:{report_id}", timeout=60, thread_local=False)
    try:
        acquired = await run_in_threadpool(lock.acquire, blocking=False)
    except RedisError as exc:
        raise HTTPException(status_code=503, detail="暂时无法生成，请稍后重试") from exc
    if not acquired:
        raise HTTPException(status_code=409, detail="该报告正在生成导读，请稍后重试")

    try:
        report = _get_owned_report(db, report_id, user_id)
        existing = db.get(ReportGuide, report_id)
        if existing:
            return {"success": True, "data": existing.result}

        title, content = report.title, report.content
        sources = load_report_references(report.sources)
        db.rollback()  # 模型调用期间不占用数据库连接
        try:
            state = await guide_graph.ainvoke({
                "user_id": user_id,
                "title": title,
                "content": content,
                "sources": sources or [],
            })
        except GuidePromptNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail="报告导读提示词尚未配置，请联系管理员") from exc
        except TimeoutError as exc:
            raise HTTPException(status_code=504, detail="生成超时，请重试") from exc
        except (OpenAIError, ValueError) as exc:
            logger.warning("报告导读生成失败 | report_id={} | {}", report_id, type(exc).__name__)
            raise HTTPException(status_code=502, detail="生成报告导读失败，请重试") from exc

        result = state["result"].model_dump(mode="json")
        db.add(ReportGuide(report_id=report_id, result=result))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            _get_owned_report(db, report_id, user_id)
            existing = db.get(ReportGuide, report_id)
            if existing is None:
                raise
            result = existing.result
        return {"success": True, "data": result}
    finally:
        try:
            await run_in_threadpool(lock.release)
        except RedisError as exc:
            logger.warning("释放报告导读生成锁失败 | report_id={} | {}", report_id, type(exc).__name__)
