from langchain_google_genai import ChatGoogleGenerativeAI
from graph.state import AgentState

# We initialize the LLM here. It relies on GOOGLE_API_KEY environment variable.
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

def llm_node(state: AgentState):
    """
    Direct LLM node. Responds to the user without any extra tools or RAG context.
    Provides standard conversational responses.
    """
    messages = state["messages"]
    response = llm.invoke(messages)
    return {"messages": [response]}
