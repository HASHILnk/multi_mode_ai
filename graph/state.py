from typing import TypedDict, Annotated, Sequence, List
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from langchain_core.documents import Document

class AgentState(TypedDict):
    """
    Represents the state of our LangGraph conversational AI system.
    """
    # Tracks the conversation history and appends new messages using add_messages
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # Detected intent of the user input (e.g., 'question', 'calculate', 'chitchat')
    intent: str
    
    # The current execution mode depending on the routed destination ('llm', 'rag', 'tool')
    mode: str

    # Retrieved documents for RAG, to avoid retrieving twice
    context_docs: List[Document]
