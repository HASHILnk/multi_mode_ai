from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from graph.state import AgentState

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

def rag_node(state: AgentState):
    """
    RAG-based response node. Retrieves documents and augments the LLM prompt.
    """
    messages = state["messages"]
    last_message = messages[-1].content
    
    # Use the context documents retrieved in the router node
    docs = state.get("context_docs", [])
    if not docs:
        context = "No specific context available."
    else:
        context = "\n\n".join([d.page_content for d in docs])
    

    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful assistant. Answer the user's question based strictly on the following context:\n\n{context}"),
        ("user", "{question}")
    ])
    
    chain = prompt | llm
    response = chain.invoke({"context": context, "question": last_message})
    
    return {"messages": [response]}
