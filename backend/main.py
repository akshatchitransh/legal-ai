from pathlib import Path
import uuid

import chromadb
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel
from pypdf import PdfReader
from backend.graph import extract_graph

from backend.llm import generate_answer
from fastapi.middleware.cors import CORSMiddleware


documents = {}

chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="legal_documents")

app = FastAPI(title="Legal AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_FOLDER = Path("uploads")
UPLOAD_FOLDER.mkdir(exist_ok=True)


def split_into_chunks(text: str, chunk_size: int = 500, overlap: int = 50):
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap

    return chunks




@app.get("/")
def home():
    return {"message": "Legal AI API is running"}


@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file",
        )

    file_path = UPLOAD_FOLDER / file.filename
    file_path.write_bytes(await file.read())

    try:
        reader = PdfReader(file_path)
        text = ""

        for page in reader.pages:
            text += (page.extract_text() or "") + "\n"
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Could not read this PDF file",
        ) from error

    chunks = split_into_chunks(text)
    document_id = file.filename
    documents[document_id] = chunks


    collection.delete(where={"document_id": document_id})

    if chunks:
        chunk_ids = [str(uuid.uuid4()) for _ in chunks]

        collection.add(
            ids=chunk_ids,
            documents=chunks,
            metadatas=[
                {"document_id": document_id, "chunk_number": i}
                for i in range(len(chunks))
            ],
        )

    return {
        "filename": file.filename,
        "page_count": len(reader.pages),
        "text_preview": text[:1000],
        "chunk_count": len(chunks),
        "first_chunk": chunks[0] if chunks else "",
        "document_id": document_id,
    }


class SearchRequest(BaseModel):
    document_id: str
    question: str


@app.post("/documents/search")
def search_document(request: SearchRequest):
    try:
        results = collection.query(
            query_texts=[request.question],
            n_results=3,
            where={"document_id": request.document_id},
        )
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Could not search this document. Upload it first.",
        ) from error

    relevant_chunks = results["documents"][0]
    source_chunks = results["metadatas"][0]

    if not relevant_chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant text found. Upload the document first.",
        )


    context_parts = []
    for chunk, metadata in zip(relevant_chunks, source_chunks):
        chunk_number = metadata["chunk_number"]
        context_parts.append(f"[Chunk {chunk_number}]\n{chunk}")

    context = "\n\n".join(context_parts)
    answer = generate_answer(request.question, context)

    return {
        "document_id": request.document_id,
        "question": request.question,
        "answer": answer,
        "relevant_chunks": relevant_chunks,
        "source_chunks": [
         {
        "chunk_number": metadata["chunk_number"],
        "document_id": metadata["document_id"],
        "text": chunk,
          }
    for chunk, metadata in zip(relevant_chunks, source_chunks)
],
    }


class GraphRequest(BaseModel):
    document_id: str

@app.post("/documents/graph")
def get_document_graph(request: GraphRequest):
    chunks = documents.get(request.document_id)

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="Document not found. Upload it again first.",
        )

    full_text = "\n\n".join(chunks)

    try:
        graph = extract_graph(full_text)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Graph extraction failed: {str(error)}",
        ) from error

    return {
        "document_id": request.document_id,
        "graph": graph,
    }    