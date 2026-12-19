from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from pypdf import PdfReader
documents = {}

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

    return {
        "filename": file.filename,
        "page_count": len(reader.pages),
        "text_preview": text[:1000],
        "chunk_count": len(chunks),
        "first_chunk": chunks[0] if chunks else "",
        "document_id": document_id,
    }