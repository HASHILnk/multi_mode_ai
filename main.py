import os
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn
import shutil

# Load environment variables FIRST
load_dotenv()

from langchain_core.messages import HumanMessage
from graph.workflow import create_workflow

# Initialize the Multi-Mode AI StateGraph
print("Initializing Multi-Mode AI System...")
app_workflow = create_workflow()

# Initialize FastAPI App
app = FastAPI(title="Multi-Mode AI API")

# Configure CORS so the frontend can communicate with the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Data Model
class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    """
    Receives a message from the user, routes it through LangGraph,
    and returns the AI's response.
    """
    state = {
        "messages": [HumanMessage(content=req.message)],
        "intent": "",
        "mode": ""
    }
    
    result = app_workflow.invoke(state)
    final_message = result["messages"][-1]
    mode = result.get("mode", "")
    
    source = None
    if mode == "rag_node":
        context_docs = result.get("context_docs", [])
        if context_docs:
            # We fetch the original filename added by Langchain loaders to 'source'
            import os
            full_source = context_docs[0].metadata.get("source", "")
            source = os.path.basename(full_source) if full_source else "Unknown Document"
    
    return {"response": final_message.content, "source": source}

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Receives a .txt document, saves it to the docs folder, 
    and triggers the RAG FAISS index to rebuild.
    """
    os.makedirs("docs", exist_ok=True)
    file_path = os.path.join("docs", file.filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Rebuild vector store
    try:
        from rag.vector_store import build_vector_store
        build_vector_store()
    except Exception as e:
        return {"status": "error", "message": str(e)}
        
        
    return {"status": "success", "message": f"Document '{file.filename}' uploaded and RAG indexed!"}

@app.get("/documents")
async def list_documents():
    """
    Returns a list of all documents uploaded to the docs folder.
    """
    os.makedirs("docs", exist_ok=True)
    files = os.listdir("docs")
    return {"documents": files}

@app.delete("/document/{filename}")
async def delete_document(filename: str):
    """
    Deletes a specific document from the docs folder and triggers the RAG FAISS index to rebuild.
    """
    file_path = os.path.join("docs", filename)
    
    if not os.path.exists(file_path):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="File not found")
        
    try:
        os.remove(file_path)
        # Rebuild vector store
        from rag.vector_store import build_vector_store
        build_vector_store()
        return {"status": "success", "message": f"Document '{filename}' deleted and index rebuilt."}
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=str(e))

# Mount the frontend directory to serve static HTML/CSS/JS files
# We will create this directory next.
os.makedirs("frontend", exist_ok=True)
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    print("Starting Web Server on http://localhost:8000")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
