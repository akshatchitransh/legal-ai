from pathlib import Path 
# for upload folder path
import chromadb
from fastapi import FastAPI, File, HTTPException, UploadFile
from pypdf import PdfReader
from pydantic import BaseModel
import uuid
documents = {}
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="legal_documents")

def split_into_chunks(text: str, chunk_size: int = 500, overlap: int = 50):
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap

    return chunks

app = FastAPI(title="Legal AI")

UPLOAD_FOLDER = Path("uploads")
UPLOAD_FOLDER.mkdir(exist_ok=True)


@app.get("/")
def home():
    return {"message": "Legal AI API is running"}

# file(...) file is required
@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file")

    file_path = UPLOAD_FOLDER / file.filename
    file_path.write_bytes(await file.read())

    reader = PdfReader(file_path)
    text = ""

    for page in reader.pages:
        text += (page.extract_text() or "") + "\n"

    chunks = split_into_chunks(text)
    document_id = file.filename
    documents[document_id] = chunks
    chunk_ids = [str(uuid.uuid4()) for _ in chunks]

    if chunks:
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
    results = collection.query(
        query_texts=[request.question],
        n_results=3,
        where={"document_id": request.document_id},
    )

    return {
        "document_id": request.document_id,
        "question": request.question,
        "relevant_chunks": results["documents"][0],
        "chunk_numbers": [
            item["chunk_number"]
            for item in results["metadatas"][0]
        ],
    }