import os
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

DOCS_PATH = "docs"

def load_documents():
    documents = []

    for file in os.listdir(DOCS_PATH):
        file_path = os.path.join(DOCS_PATH, file)

        if file.endswith(".txt"):
            loader = TextLoader(file_path)

        elif file.endswith(".pdf"):
            loader = PyPDFLoader(file_path)

        else:
            continue

        documents.extend(loader.load())

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )

    docs = splitter.split_documents(documents)

    print(f"Loaded {len(docs)} document chunks.")

    return docs