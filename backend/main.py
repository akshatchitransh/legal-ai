from fastapi import FastAPI

app = FastAPI(title="Legal AI")

@app.get("/")
def home():
    return {"message": "Legal AI API is running"}