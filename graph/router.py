from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from graph.state import AgentState
from rag.vector_store import retrieve_relevant_docs

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

class IntentDetection(BaseModel):
    intent: str = Field(description="The detected intent. Must be one of: 'direct_chat', 'tool_use'")

# Provide the schema to Gemini for structured output
intent_llm = llm.with_structured_output(IntentDetection)


def detect_intent(state: AgentState):
    """
    Node that detects the intent of the user's latest message and assigns an execution mode.
    """
    messages = state["messages"]
    last_message = messages[-1].content
    
    prompt = f"""
    Analyze the user's input and determine the required action mode:
    
    1) 'direct_chat': The user is just chatting, saying hello, or asking general questions that do not require external tool usage or data retrieval.
    2) 'tool_use': The user is asking for a calculation, date/time, currency conversion, GitHub/MCP server information, tool discovery, repository data, or any request that should use an external tool.
    
    If the user asks about tools, servers, or external resources, choose 'tool_use'.
    
    User Input: {last_message}
    """
    
    try:
        result = intent_llm.invoke(prompt)
        intent = result.intent
    except Exception as e:
        # Fallback in case of parsing failure
        intent = 'direct_chat'
    
    context_docs = []
    
    # Map the intent to the expected node target block in our workflow
    if intent == 'tool_use':
        mapped_mode = 'tool_node'
    else:
        # It's a chat intent. Now let's check if there are relevant documents in the vector DB.
        context_docs = retrieve_relevant_docs(last_message, distance_threshold=1.0)
        
        if context_docs:
            mapped_mode = 'rag_node'
            intent = 'rag_query' # Update intent for clarity
        else:
            mapped_mode = 'llm_node'
        
    return {"intent": intent, "mode": mapped_mode, "context_docs": context_docs}

def route_request(state: AgentState) -> str:
    """
    Conditional edge router that directs the flow based on the assigned mode.
    """
    return state["mode"]
