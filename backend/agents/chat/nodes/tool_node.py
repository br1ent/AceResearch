from langchain_core.messages import ToolMessage


async def execute_tool(call, available_tools):
    try:
        return await available_tools[call["name"]].ainvoke(call)
    except Exception:
        return ToolMessage(content="工具暂不可用，请稍后重试。", tool_call_id=call["id"], status="error")
