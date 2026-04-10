from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, SystemMessage
from tools.calculator import calculator
from tools.date_tool import get_current_date
from tools.currency_tool import convert_currency
from tools.mcp_client import (
    query_mcp_resources,
    list_mcp_tools,
    call_mcp_tool,
    get_mcp_server_info,
    list_my_github_repositories
)
from graph.state import AgentState

# Group the tools - includes both local tools and MCP server tools
tools_list = [
    calculator,
    get_current_date,
    convert_currency,
    query_mcp_resources,
    list_mcp_tools,
    call_mcp_tool,
    get_mcp_server_info,
    list_my_github_repositories
]

# This node simply executes tool calls requested by the LLM
tool_executor = ToolNode(tools_list)

# The agentic LLM that has knowledge of the tools
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
llm_with_tools = llm.bind_tools(tools_list)

def tool_agent(state: AgentState):
    """
    LLM node that has access to tools. 
    It evaluates the user's message and generates a tool call if required.
    """
    messages = [
        SystemMessage(content="You are a GitHub MCP tool assistant. When the user asks about MCP, treat it as the GitHub Copilot MCP server and not Minecraft Coder Pack. Use the available tool set to answer questions about GitHub, tools, repositories, and server capabilities."),
        *state["messages"]
    ]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

def should_continue(state: AgentState) -> str:
    """
    Determines if the tool_agent produced a tool call, dictating if we route to the executor or end.
    """
    messages = state["messages"]
    last_message = messages[-1]
    
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "continue"
    return "end"
