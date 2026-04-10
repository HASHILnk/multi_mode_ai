from langgraph.graph import StateGraph, START, END
from graph.state import AgentState
from graph.router import detect_intent, route_request
from nodes.llm_node import llm_node
from nodes.rag_node import rag_node
from nodes.tool_node import tool_agent, tool_executor, should_continue

def create_workflow():
    """
    Constructs and returns the compiled LangGraph StateGraph.
    """
    workflow = StateGraph(AgentState)
    
    # 1. Add all nodes
    workflow.add_node("intent_detection", detect_intent)
    workflow.add_node("llm_node", llm_node)
    workflow.add_node("rag_node", rag_node)
    workflow.add_node("tool_node", tool_agent)
    workflow.add_node("tool_executor", tool_executor)
    
    # 2. Add Entry Point
    workflow.add_edge(START, "intent_detection")
    
    # 3. Add Intent Router (conditional edge)
    workflow.add_conditional_edges(
        "intent_detection",
        route_request,
        {
            "llm_node": "llm_node",
            "rag_node": "rag_node",
            "tool_node": "tool_node"
        }
    )
    
    # 4. Tool Execution Loop
    # If the tool_agent decides it needs tools, it goes to tool_executor, then back to tool_agent.
    # Otherwise, it ends the workflow.
    workflow.add_conditional_edges(
        "tool_node",
        should_continue,
        {
            "continue": "tool_executor",
            "end": END
        }
    )
    workflow.add_edge("tool_executor", "tool_node")
    
    # 5. Connect other nodes to END
    workflow.add_edge("llm_node", END)
    workflow.add_edge("rag_node", END)
    
    return workflow.compile()
