import json
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.chat import Conversation, Message
from models.user import User
from services.chat.service import ChatService


class ResearchMemoryTest(unittest.TestCase):
    def test_cadence_and_separation(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        sessions = sessionmaker(bind=engine)
        for table in (User.__table__, Conversation.__table__, Message.__table__):
            table.create(engine)
        with sessions.begin() as db:
            db.add(User(id=1, username="tester", email="test@example.org", photo="", password_hash="",
                        memory="已有偏好", kb_memory="文献库偏好"))
            db.add(Conversation(id=1, user_id=1, mode="chat"))
            for i in range(1, 12):
                db.add(Message(id=i, user_id=1, conversation_id=1, role="user", msg_type="text", content=str(i)))

            db.add(Conversation(id=2, user_id=1, mode="knowledge"))
            for i in range(12, 17):
                db.add(Message(id=i, user_id=1, conversation_id=2, role="user", msg_type="text", content=str(i)))

        with (patch("config.database.SessionLocal", sessions),
              patch("agents.memory.nodes.extract.get_prompt") as prompt,
              patch("agents.memory.nodes.extract.get_chat_llm") as model):
            prompt.return_value = "test"
            invoke = model.return_value.invoke
            invoke.return_value.content = json.dumps({"memory_summary": "新的研究偏好"})
            for i in range(1, 12):
                ChatService._extract_preferences(1, 1, "chat", i)
            self.assertEqual(invoke.call_count, 2)
            payload = json.loads(invoke.call_args.args[0][1].content)
            self.assertEqual((payload["mode"], payload["dialogue"].splitlines()), ("chat", ["6", "7", "8", "9", "10"]))
            invoke.return_value.content = json.dumps({"memory_summary": "新的阅读偏好"})
            ChatService._extract_preferences(2, 1, "knowledge", 16)
            payload = json.loads(invoke.call_args.args[0][1].content)
            self.assertEqual((payload["mode"], payload["existing_memory"]), ("knowledge", "文献库偏好"))
            self.assertEqual(payload["dialogue"].splitlines(), ["12", "13", "14", "15", "16"])
            self.assertEqual([call.args for call in prompt.call_args_list], [("memory", "extract")] * 3)
        with sessions() as db:
            user = db.get(User, 1)
            self.assertEqual((user.memory, user.kb_memory), ("新的研究偏好", "新的阅读偏好"))
