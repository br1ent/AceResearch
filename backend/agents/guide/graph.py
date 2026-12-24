"""报告导读工作流：START → guide → END。"""
from langgraph.graph import END, START, StateGraph

from agents.guide.nodes.guide import guide_node
from agents.guide.state import GuideState


_builder = StateGraph(GuideState)
_builder.add_node("guide", guide_node)
_builder.add_edge(START, "guide")
_builder.add_edge("guide", END)
guide_graph = _builder.compile()
