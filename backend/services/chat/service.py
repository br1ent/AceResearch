"""研究助手 / 知识检索服务：LangGraph 上下文组装 + ReAct 工具循环 + DeepSeek 流式输出"""
import asyncio
import json

from langchain_core.messages import AIMessage
from models.chat import Message
from schemas.chat.chat import MessageOut

from config.agents import get_agent_settings
from agents.chat.graph import ChatGraph
from agents.chat.state import ChatState
from agents.chat.tools import CHAT_TOOLS, KB_TOOLS, paper_search_tool
from agents.chat.nodes.tool_node import execute_tool
from utils.user_llm import get_chat_llm
from utils.logger import logger

settings = get_agent_settings()

chat_graph = ChatGraph()


class ChatService:
    def __init__(self, db_session):
        self.db = db_session
        from services.chat.conversation import ConversationService
        self.conv_service = ConversationService(db_session)

    @staticmethod
    async def _run_memory_extraction(conversation_id, user_id, mode, user_message_id):
        try:
            await asyncio.to_thread(ChatService._extract_preferences, conversation_id, user_id, mode, user_message_id)
        except Exception:
            logger.exception("用户偏好提取失败")

    @staticmethod
    def _extract_preferences(conversation_id, user_id, mode, user_message_id):
        from agents.memory.graph import MemoryGraph
        from config.database import SessionLocal
        from models.user import User

        if mode not in ("chat", "knowledge"):
            return
        with SessionLocal() as db:
            turns = db.query(Message).filter(
                Message.conversation_id == conversation_id, Message.user_id == user_id,
                Message.role == "user", Message.msg_type == "text", Message.id <= user_message_id,
            )
            if turns.count() % 5:
                return
            recent = turns.order_by(Message.id.desc()).limit(5).all()
            field = User.kb_memory if mode == "knowledge" else User.memory
            existing = db.query(field).filter(User.id == user_id).scalar()
            dialogue = "\n".join(m.content[:2000] for m in reversed(recent))
        result = MemoryGraph().invoke({
            "mode": mode, "user_id": user_id, "dialogue": dialogue, "existing_memory": existing or "",
            "memory_updated": False, "memory_summary": existing or "",
        })
        if result.get("memory_updated"):
            with SessionLocal() as db:
                db.query(User).filter(User.id == user_id, field == existing).update(
                    {field: result["memory_summary"]}, synchronize_session=False
                )
                db.commit()

    def _get_current_user_id(self, conversation_id: int) -> int:
        from models.chat import Conversation as ConvModel
        conv = self.db.query(ConvModel).filter(ConvModel.id == conversation_id).first()
        return conv.user_id if conv else 0

    async def chat_stream(self, conversation_id: int, user_message: str, mode: str = "chat", *, system_prompt: str, paper_result_id: int | None = None):
        linked_result = None
        if mode == "chat":
            results = self.db.query(Message).filter_by(conversation_id=conversation_id, msg_type="academic_results")
            latest = results.order_by(Message.id.desc()).first()
            if paper_result_id is not None:
                linked_result = results.filter_by(id=paper_result_id).first()
                if linked_result is None:
                    yield "该论文列表不属于当前会话，请重新选择。"
                    return
            elif latest:
                previous = self.db.query(Message).filter(
                    Message.conversation_id == conversation_id, Message.role == "user",
                    Message.id > latest.id, Message.metadata_json.isnot(None),
                ).order_by(Message.id.desc()).first()
                reference = json.loads(previous.metadata_json).get("paper_result_id") if previous else None
                linked_result = results.filter_by(id=reference).first() if reference else latest

        question = self.conv_service.add_message(
            conv_id=conversation_id, role="user", content=user_message, msg_type="text",
            metadata_json=json.dumps({"paper_result_id": linked_result.id}) if linked_result else None,
        )
        uid = self._get_current_user_id(conversation_id)

        # 知识库模式绑定知识库工具，不带联网搜索
        tools = [*CHAT_TOOLS, paper_search_tool(uid)]
        if mode == "knowledge":
            import agents.chat.tools as tools_mod
            tools_mod._current_user_id.set(uid)
            tools = KB_TOOLS

        # 1. 通过 LangGraph 组装上下文
        state: ChatState = chat_graph.invoke({
            "conversation_id": conversation_id,
            "user_message": user_message,
            "user_id": uid,
            "mode": mode,
            "system_prompt": system_prompt,
            "memory_text": "",
            "history": [],
            "messages": [],
            "iteration": 0,
            "max_iterations": settings.CHAT_MAX_ITERATIONS,
        })
        messages = state["messages"]
        history = state["history"]

        if linked_result:
            messages.insert(-1, AIMessage(content="当前引用的论文列表（按卡片编号从 1 排列）：" + linked_result.content))

        available_tools = {tool.name: tool for tool in tools}
        # 2. ReAct 循环：LLM 流式调用 + 工具执行
        llm = get_chat_llm(
            uid,
            temperature=settings.DEEPSEEK_TEMPERATURE,
            max_tokens=settings.DEEPSEEK_MAX_TOKENS,
        )
        llm_with_tools = llm.bind_tools(tools)
        full_reply = ""

        paper_results_sent = False
        while True:
            full_msg = None
            buffered_chunks = []
            saw_tool_call = False

            try:
                async for chunk in llm_with_tools.astream(messages):
                    buffered_chunks.append(chunk)
                    if chunk.tool_call_chunks:
                        saw_tool_call = True
                    elif chunk.content and not saw_tool_call:
                        full_reply += chunk.content
                        yield chunk.content
            except Exception as e:
                logger.warning("ChatStream LLM 流式输出失败: {}", e)
                if full_reply:
                    break
                full_reply = "抱歉，请求超时，请重试"
                yield full_reply
                break

            if buffered_chunks:
                full_msg = buffered_chunks[0]
                for c in buffered_chunks[1:]:
                    full_msg += c

            if full_msg is None:
                break

            messages.append(full_msg)

            has_tool_calls = saw_tool_call or (hasattr(full_msg, 'tool_calls') and full_msg.tool_calls)

            # 没有 tool_calls → 最终回复完成
            if not has_tool_calls:
                break

            # 有 tool_calls → 执行工具
            for call in full_msg.tool_calls:
                if call["name"] == "find_papers":
                    yield {"type": "status", "content": "正在检索相关论文…"}
                result = await execute_tool(call, available_tools)
                messages.append(result)
                if call["name"] == "find_papers":
                    if not isinstance(result.artifact, list):
                        full_reply = "论文检索暂不可用，请稍后重试。"
                        yield full_reply
                        break
                    saved = self.conv_service.add_message(
                        conversation_id, "assistant", json.dumps(result.artifact, ensure_ascii=False), "academic_results"
                    )
                    paper_results_sent = True
                    yield {"type": "academic_results", "message": MessageOut.model_validate(saved).model_dump(mode="json")}
                    break
            if paper_results_sent or any(call["name"] == "find_papers" for call in full_msg.tool_calls):
                break
            state["iteration"] += 1

            # 超过最大轮次 → 强制结束
            if state["iteration"] >= state["max_iterations"]:
                break

        # 兜底：如果没产出内容
        if not full_reply and not paper_results_sent:
            full_reply = "暂未生成回答，请重试。"
            yield full_reply

        # 3. 保存回复
        from models.chat import Conversation as ConvModel
        conv = self.db.query(ConvModel).filter(ConvModel.id == conversation_id).first()
        if conv and len(history) <= 2:
            short_title = user_message[:30] + ("..." if len(user_message) > 30 else "")
            self.conv_service.update_title(conversation_id, short_title)

        if not paper_results_sent:
            self.conv_service.add_message(conv_id=conversation_id, role="assistant", content=full_reply, msg_type="text")

        if uid:
            asyncio.create_task(self._run_memory_extraction(conversation_id, uid, mode, question.id))
