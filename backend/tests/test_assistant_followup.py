"""Run from backend: python -m unittest discover -s tests -p test_assistant_followup.py"""
import json
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import FastAPI
from langchain_core.messages import AIMessageChunk, ToolMessage
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from config.database import get_db
from models.chat import Conversation, Message
from models.user import User
from routers.chat import conversations, stream
from services.research.academic import AcademicPaper
from utils.auth import get_current_user


class ScriptedModel:
    def __init__(self):
        self.inputs = []

    def bind_tools(self, tools):
        return self

    async def astream(self, messages):
        self.inputs.append(list(messages))
        last = messages[-1]
        if isinstance(last, ToolMessage):
            yield AIMessageChunk(content="已找到两篇。")
        elif last.content.startswith("找"):
            yield AIMessageChunk(content="", tool_call_chunks=[{
                "name": "find_papers", "args": json.dumps({"query": "recall", "start_year": 2024, "end_year": 2024}),
                "id": "search", "index": 0,
            }, {"name": "find_papers", "args": json.dumps({"query": "duplicate"}), "id": "second", "index": 1}])
        else:
            yield AIMessageChunk(content="第二篇研究了召回率。")


class AssistantFollowupTest(unittest.IsolatedAsyncioTestCase):
    async def test_search_reload_followups_and_isolation(self):
        engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        for table in (User.__table__, Conversation.__table__, Message.__table__):
            table.create(engine)
        sessions = sessionmaker(bind=engine)

        def database():
            with sessions() as db:
                yield db

        app = FastAPI()
        app.include_router(stream.router)
        app.include_router(conversations.router)
        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1)
        papers = [AcademicPaper(title=t, authors=[], year=2024, abstract=a, url="") for t, a in
                  [("论文甲", "精确率"), ("论文乙", "实验材料" * 200 + "末尾指标：召回率")]]
        model = ScriptedModel()
        with ExitStack() as stack:
            for target, value in [
                ("routers.chat.stream.require_deepseek_key", lambda uid: None),
                ("routers.chat.stream.require_prompt", lambda *args: ""),
                ("agents.chat.nodes.context.SessionLocal", sessions),
                ("services.chat.service.get_chat_llm", lambda *args, **kwargs: model),
                ("services.research.academic.add_recommendations", AsyncMock()),
                ("services.chat.service.ChatService._run_memory_extraction", AsyncMock()),
            ]:
                stack.enter_context(patch(target, value))
            search = stack.enter_context(patch("services.research.academic.search_papers", AsyncMock(return_value=papers)))
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                async def send(message, **kwargs):
                    response = await client.post("/api/chat/send/stream", json={"message": message, **kwargs})
                    response.raise_for_status()
                    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]

                events = await send("找 2024 年的论文")
                self.assertEqual([e["type"] for e in events], ["meta", "status", "academic_results", "done"])
                cid, card = events[0]["conversation_id"], events[2]["message"]
                history = await client.get(f"/api/chat/conversations/{cid}/messages")
                self.assertEqual(len(history.json()["data"]), 2)
                self.assertEqual(history.json()["data"][1], card)
                await send("解释第二篇里的召回率", conversation_id=cid)
                context = model.inputs[-1][-2].content
                self.assertLess(context.index("论文甲"), context.index("论文乙"))
                self.assertIn("末尾指标：召回率", context)
                await send("它的指标是什么意思？", conversation_id=cid)
                self.assertEqual(model.inputs[-1][-2].content, context)
                self.assertIn("解释第二篇里的召回率", [msg.content for msg in model.inputs[-1]])
                search.assert_awaited_once_with("recall", 2024, 2024)

                search.return_value = [papers[0]]
                await send("找另一组论文", conversation_id=cid)
                await send("先前列表的第二篇用了哪个指标", conversation_id=cid, paper_result_id=card["id"])
                await send("继续解释该指标", conversation_id=cid)
                self.assertEqual(model.inputs[-1][-2].content, context)
                other = await send("解释第二篇里的召回率", paper_result_id=card["id"])
                self.assertIn("不属于当前会话", other[1]["content"])
                rejected = await client.post("/api/chat/send/stream", json={"mode": "research", "message": "查论文"})
                self.assertEqual(rejected.status_code, 400)
