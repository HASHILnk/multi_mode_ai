# Multi-Mode Conversational AI System

                              User Input
                                 ↓
                         Intent Detection (Router)
                       ↓           ↓               ↓
                ┌──────────────┬──────────────┬──────────────┐
                │   LLM Node   │   RAG Node   │  Tool Node   │
                └──────────────┴──────────────┴──────────────┘
                                   ↓
                            Response to User





## 1. Project Overview
The **Multi-Mode Conversational AI System** is an intelligent assistant designed to dynamically route user queries to the most appropriate execution engine. Using **LangGraph** to manage state and workflows, the system evaluates user intent in real-time and directs the conversation into one of three distinct modes: Direct LLM Chat, Tool Execution, or Retrieval-Augmented Generation (RAG). 

By leveraging **Google Gemini** for generation and reasoning, alongside **HuggingFace** embeddings and a local **FAISS** vector store for document context, this project demonstrates a highly modular, extensible, and robust implementation of modern agentic architectures.

## 2. System Architecture
The application is built around a directed cyclic graph (state machine) supervised by a conceptual "Router" node. When a user input is received, the architecture processes it as follows:

1. **State Initialization**: The user's query is appended to the message history in the global `AgentState`.
2. **Intent Detection**: The Router Node analyzes the input using Gemini structured output to classify the exact intent (`direct_chat`, `tool_use`, or `rag_query`).
3. **Execution Routing**: Based on the detected intent, a conditional edge passes execution to the corresponding specialized node.
4. **Response Generation**: The target node processes the state, potentially running external functions or querying the vector database, and updates the state with the final AI response.

## 3. Workflow Explanation (StateGraph Routing)
**LangGraph's `StateGraph`** is the backbone of the system's workflow. It allows us to define nodes (computational steps like LLM calls or tool execution) and edges (the paths between nodes).
- The graph begins at the `router` node.
- The `router` relies on a conditional edge function (`route_request(state)`) that inspects the detected intent and dynamically branches execution to either `llm_node`, `tool_node`, or `rag_node`.
- Once the target node completes its task and generates a message, the graph transitions to the specialized `END` node, concluding the current run cycle and returning the outcome to the user interface.

## 4. Explanation of LLM Mode (`llm_node`)
This is the default conversational mode. When a user says "Hello", asks for a joke, or requests general creative writing, the router directs the query here. The `llm_node` invokes the `ChatGoogleGenerativeAI` model directly with the entire conversation history, generating a standard, un-augmented language model response.

## 5. Explanation of RAG Mode (`rag_node`)
When the user asks questions specific to the project's internal documentation (e.g., "What does the document say about AI basics?"), the router directs the flow to the RAG mode. 
- The `rag_node` accesses a FAISS retriever initialized with the local text documents.
- It uses the user's query to perform a similarity search using HuggingFace sentence transformer embeddings to fetch relevant text chunks.
- These chunks are then injected into a custom prompt template alongside the user's question. This forces the LLM to ground its answer strictly on the provided internal context.

## 6. Explanation of Tool Mode (`tool_node`)
For queries requiring real-time actions, external data, or deterministic execution (e.g., "What is 42 * 17?", "What is the date today?", "Convert 50 USD to EUR"), the system routes to the Tool Agent.
- The LLM within this node is explicitly bound with custom Python functions (`bind_tools()`).
- The LLM reasons over the query, decides which tool to call, and generated a `tool_call` request.
- The `ToolNode` executes the arbitrary Python logic corresponding to that tool request and feeds the exact results back into the context window for the LLM to synthesize into a natural response.

## 7. Folder Structure
```text
multi_mode_ai/
│
├── graph/
│   ├── router.py       # Detects intent using structured output and dictates the routing edge.
│   ├── state.py        # Defines TypedDict 'AgentState' to hold message history and metadata.
│   └── workflow.py     # Connects nodes and conditional edges using LangGraph StateGraph.
│
├── nodes/
│   ├── llm_node.py     # Standard Chat implementation passing messages directly to Gemini.
│   ├── rag_node.py     # Invokes the retriever, builds prompt context, and executes LLM chain.
│   └── tool_node.py    # Binds tools and leverages LangGraph Prebuilt ToolNode for execution.
│
├── rag/
│   ├── loader.py       # Loads local .txt files and chunks them via RecursiveCharacterTextSplitter.
│   └── vector_store.py # Ingests chunks, embeds via HuggingFace, and caches the FAISS index.
│
├── tools/
│   ├── calculator.py   # Tool function for evaluating mathematical expressions.
│   ├── currency_tool.py# Tool function for mock currency conversion.
│   └── date_tool.py    # Tool function for retrieving current localized date/time.
│
├── docs/               # Local text documents (e.g., 'ai_basics.txt') processed by RAG.
├── .env                # Stores environment variables like GOOGLE_API_KEY.
├── requirements.txt    # Project Python dependencies.
└── main.py             # App entry point, spins up the StateGraph and interactive CLI loop.
```

## 8. Setup Instructions
**Prerequisites:** Python 3.9+ and a Google Gemini API Key.

1. **Clone or Download the Repository** to your local machine.
2. **Create a Virtual Environment**:
   ```bash
   python -m venv .venv
   ```
3. **Activate the Environment**:
   - Windows: `.\.venv\Scripts\activate`
   - Mac/Linux: `source .venv/bin/activate`
4. **Set Up the API Key**:
   Create a `.env` file in the root directory:
   ```env
   GOOGLE_API_KEY=your_actual_gemini_api_key_here
   ```

## 9. Required Dependencies
Install the required packages using the `.txt` file or pip:
```bash
pip install -r requirements.txt
# Alternatively:
pip install langchain langgraph langchain-google-genai langchain-community faiss-cpu python-dotenv fastapi uvicorn sentence-transformers langchain-text-splitters
```

## 10. How to Run the System
Ensure your virtual environment is active, then launch the main interactive terminal:
```bash
python main.py
```
You will be greeted with an initialized system where you can type your queries. Ensure that any documents you want the RAG to query are populated in the `docs` folder.

## 11. Example Queries for Testing

**Testing Direct LLM:**
- *"Hello! How are you today?"*
- *"Can you write a short poem about coding?"*

**Testing Tool Agent:**
- *"What is the date today?"*
- *"Can you calculate 145 times 432 for me?"*
- *"How much is 100 USD in EUR right now?"*

**Testing RAG System:**
*(Assuming you populated `docs/ai_basics.txt` with information regarding transformers)*
- *"What does the document say about transformers?"*
- *"According to the text, what is machine learning?"*

## 12. Why LangGraph Was Used
Traditional linear LLM chains (like `LLMChain` or basic sequential Runnables) struggle when application logic becomes non-deterministic. If an agent needs to loop back, ask clarifying questions, or conditionally execute wildly different paths, standard chains become rigid and complex.
LangGraph was chosen because it models applications as graphs (state machines). This allows us to explicitly define state tracking, implement sophisticated conditional logic (our Router), define cyclical tool execution loops securely, and create a system that is transparent, observable, and easy to extend.

## 13. Future Improvements
- **FastAPI Migration**: The application is currently a terminal CLI but is structured perfectly to be wrapped in FastAPI endpoints for frontend UI integration.
- **Dynamic File Ingestion**: Expand the RAG pipeline to dynamically upload and ingest PDFs or URLs at runtime instead of hardcoding the `docs` loader path.
- **Memory Persistence**: Implement SQLite or PostgreSQL checkout/checkpointer in LangGraph to allow users to maintain completely separate conversational sessions over longer timeframes.
- **Enhanced Tools**: Expose real REST API connectivity in the currency tools, or add Wikipedia/Tavily search tools for web grounding.
