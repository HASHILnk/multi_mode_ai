from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from rag.loader import load_documents
from langchain_core.documents import Document
from typing import List, Tuple

_vector_store = None
_embeddings = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
    return _embeddings

def get_retriever():
    global _vector_store
    if _vector_store is None:
        build_vector_store()

    return _vector_store.as_retriever(search_kwargs={"k": 3})

def build_vector_store():
    global _vector_store
    embeddings = get_embeddings()
    docs = load_documents()
    
    if docs:
        _vector_store = FAISS.from_documents(docs, embeddings)
        print(f"Loaded {len(docs)} document chunks into FAISS.")
    else:
        # Create an empty vector store to avoid NoneType errors
        dummy_doc = Document(page_content="empty", metadata={"source": "dummy"})
        _vector_store = FAISS.from_documents([dummy_doc], embeddings)
        
    return True

def retrieve_relevant_docs(query: str, distance_threshold: float = 1.0) -> List[Document]:
    """
    Retrieves documents that are below the distance threshold.
    L2 distance means lower is more similar.
    Returns empty list if only the dummy document is found or if no documents meet the threshold.
    """
    global _vector_store
    
    if _vector_store is None:
        build_vector_store()
        
    # Perform similarity search with scores
    results_with_scores: List[Tuple[Document, float]] = _vector_store.similarity_search_with_score(query, k=3)
    
    relevant_docs = []
    
    for doc, score in results_with_scores:
        # Ignore our dummy document
        if doc.metadata.get("source") == "dummy":
            continue
            
        # Check against threshold (FAISS uses L2 distance, so lower is better)
        if score <= distance_threshold:
            relevant_docs.append(doc)
            
    return relevant_docs